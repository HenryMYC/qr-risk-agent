# QR Risk Agent Iteration 2 项目说明（Backend 负责范围）

> 本文件只说明 Backend 的真实实现和交付边界。`agent/`、`frontend/` 以及跨模块联调/测试由其他同学负责，本文不把这些模块的计划或 Mock 结果写成 Backend 已完成的工作。

## 1. 当前结论

当前工作在本地分支 `feat/backend-api-i2` 上进行，分支从最新 `main` 初始化，未在 `main` 上开发。Backend 已在 Iteration 1 URL-only MVP 的基础上完成 Iteration 2 的主要后端链路：

```text
上传 PNG/JPEG
  -> 文件大小/类型保护
  -> OpenCV 解码 raw payload
  -> OCR ImageContext（可选，失败不阻断）
  -> deterministic PayloadClassifier
  -> Backend Agent adapter（超时/并发/输出校验）
  -> 脱敏后的 AnalysisResponseV2
```

已完成的 Backend 能力：

- 严格的 Iteration 2 Pydantic Contract 模型；
- 7 种 `PayloadType` 的确定性分类：`web_url`、`payment`、`wechat_contact_card`、`app_deep_link`、`plain_text`、`wifi`、`unknown`；
- decoder 返回完整 raw payload，不再要求二维码内容必须是 URL；
- embedded/旋转/低清等当前数据样本的二维码解码；
- 可选 Tesseract OCR，返回 `success`、`empty` 或 `unavailable`；
- V2 `/api/analyze-qr` 响应、Agent V2 adapter、错误映射和敏感值脱敏；
- 进程内有界 TTL observation cache，不缓存 OCR unavailable，不缓存最终 context-aware 结果；
- 保留 `/api/analyze-url` 作为 Iteration 1 兼容接口。

Backend 不负责最终的语义风险推理，也不负责根据图片文字自行决定 `match`/`mismatch` 或风险等级。当前 Mock Agent 对非 Web 类型返回 `unknown/not_assessed`，这是测试用占位结果，不代表 Agent 语义能力已经完成。

## 2. 仓库构成与责任边界

```text
frontend/       React/Vite 前端；其他同学负责
backend/        FastAPI、QR 解码、分类、OCR observation、API、adapter；我负责
agent/          URL 风险 Agent、模型、工具和外部服务；其他同学负责
sandbox_worker/ 隔离浏览器服务；Agent/联调范围
data/           Iteration 2 图片、CSV 元数据和标签；只读使用，不修改
docs/           项目和交付说明
docker/         容器化运行配置
```

Backend 只修改 `backend/` 以及本文件这类 Backend 说明；不会修改 `frontend/`、`agent/`、`data/` 或共享 Contract 文档。

## 3. Backend 目录

```text
backend/
├── app/
│   ├── main.py                     # FastAPI 创建、CORS、统一异常、线程池、cache
│   ├── config.py                   # .env 配置读取
│   ├── schemas.py                  # Iteration 1 legacy 请求/响应模型
│   ├── exceptions.py               # AppError、DecodeError 和错误工厂
│   ├── contracts/models_v2.py      # Iteration 2 唯一公共 Contract source of truth
│   ├── api/routes.py               # health、analyze-url、analyze-qr
│   ├── agent/service.py             # Mock/Real adapter、V2 boundary、并发和超时
│   └── services/
│       ├── qr_decoder.py           # OpenCV raw payload decoder
│       ├── payload_classifier.py    # 7 类 deterministic classifier/parser
│       ├── image_context.py         # 可选 Tesseract OCR observation
│       ├── cache.py                 # 有界线程安全 TTL cache
│       └── url_validation.py        # legacy HTTP(S) URL 格式校验
├── tests/                          # Backend unit/contract/API/concurrency tests
├── requirements.txt
├── requirements-dev.txt
├── pytest.ini
└── .env.example
```

## 4. 公开接口

### 4.1 `GET /api/health`

返回：

```json
{"status": "ok", "agent_mode": "mock"}
```

### 4.2 `POST /api/analyze-url`（legacy compatibility）

请求体：

```json
{"url": "https://www.monash.edu", "source": "manual_input"}
```

该接口继续使用 Iteration 1 的 flat URL 响应和 `validate_url()`，只接受合法 HTTP(S) URL。它不是 Iteration 2 多类型二维码的主入口。

### 4.3 `POST /api/analyze-qr`（Iteration 2 主入口）

使用 `multipart/form-data` 上传字段 `file`，允许 `image/png` 和 `image/jpeg`，默认最大 5 MiB。

成功响应的顶层字段固定为：

```text
success, analysis_id, payload, image_context, assessment, tool_runs, meta
```

`payload` 字段包括：

```text
payload_type, platform, scheme, display_content,
classification_confidence, details
```

`assessment` 包括风险字段、`context_assessment` 和证据。`context_assessment.status` 只接受 `match`、`mismatch`、`not_assessed`；Backend 只传递/校验 Agent 结果，不自行生成语义结论。

`unknown` 是二维码已成功解码但无法归入已支持类型时的 HTTP 200 成功结果；只有图片没有可读二维码时才返回 `QR_NOT_FOUND`。

支付 token、WeChat 联系人 token、Wi-Fi 密码不会进入 public `display_content` 或 `details`；Wi-Fi 只保留 `password_present`。

## 5. 处理流程和 Agent 边界

二维码请求的 Backend 流程是：

1. 校验 MIME type 和上传大小；
2. 同一份原图并行执行 QR decode 和 OCR；
3. `decode_qr(image_bytes) -> str` 返回完整 raw string；
4. `classify_payload(raw) -> QRPayloadInternal` 只做观察和解析，不打开 URL、不付款、不加好友、不启动 App、不连接 Wi-Fi；
5. 通过 `analyze_payload(payload, image_context, analysis_id) -> AgentResultV2` 边界调用 Agent；
6. 当前 legacy URL Agent 只对 `web_url` 走 Backend adapter；非 Web 类型在没有 V2 Agent callable 时返回受控 `AGENT_UNAVAILABLE`；
7. 严格校验 Agent 输出，再生成脱敏的 `AnalysisResponseV2`。

Backend-owned V2 Agent 形状为：

```python
analyze_payload(
    payload: QRPayloadInternal,
    image_context: ImageContext,
    analysis_id: str,
) -> AgentResultV2
```

Backend 不修改 `agent/` 内部实现，不复制 Agent 的 URL 工具、LLM prompt、风险算法或语义判断。

## 6. 错误和安全策略

| 错误码 | HTTP | 说明 |
|---|---:|---|
| `UNSUPPORTED_FILE_TYPE` | 415 | 不是 PNG/JPEG |
| `FILE_TOO_LARGE` | 413 | 超过上传上限 |
| `QR_NOT_FOUND` | 422 | 图片没有可读 QR；由 `DecodeError` 控制 |
| `INVALID_URL` | 422 | 仅 legacy `/api/analyze-url` 的 URL 校验错误 |
| `AGENT_TIMEOUT` | 504 | 等待并执行 Agent 超时 |
| `AGENT_INVALID_OUTPUT` | 502 | Agent 输出不符合严格模型 |
| `AGENT_UNAVAILABLE` | 503 | Agent/V2 callable 不可用 |
| `INTERNAL_ERROR` | 500 | 未预期错误，响应不泄露内部异常 |

其他安全边界：

- 非 Web payload 不经过 legacy URL validator，也不进入 URL 执行工具；
- 日志只记录 `analysis_id`、阶段、状态、耗时、类型和错误码，不记录 raw payload、token、Wi-Fi 密码、完整 OCR 或 HTML；
- cache 只在当前进程生效，重启或多 worker 不共享；
- cache 只存稳定的 decode/OCR observation，不复用不同图片上下文的最终风险结果；
- OCR 不可用时主 QR 分析仍可返回，`image_context.extraction_status` 为 `unavailable`。

## 7. 数据实际状态和 Backend 验证

当前 `data/dataset_iteration2.csv` 实际为 101 条记录，不采用旧 README 的 85 条数字：

- development 67 条，evaluation 26 条，demo 8 条；
- 7 类 payload 均出现；
- 包含 embedded posters、match/mismatch 元数据、WeChat contact positive、plain text demo、generic vCard boundary 和 unknown opaque payload；
- 92 条记录标记为可解码，9 条是 decode failure/空类型。

本轮真实验证：

```bash
.venv/bin/python -m pytest backend -q
# 83 passed

.venv/bin/python -m compileall -q backend/app backend/tests
git diff --check
```

数据冒烟结果：92 条可解码样本的 raw payload 与 CSV 预期完全一致，分类 mismatch 为 0；27 个 embedded 样本在当前机器的 Tesseract 适配器均返回 OCR `success`。这些数字是本轮实际命令结果，不是历史报告数字。

## 8. 环境配置计划

### 8.1 Backend 本地环境

```bash
cd /Users/linluchen/Monash_S1/5238/qr-risk-agent
python3.11 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r backend/requirements-dev.txt
cp backend/.env.example backend/.env
.venv/bin/python -m pytest backend -q
```

OCR 若要启用，需要部署环境提供 `tesseract` 命令；没有该命令时 Backend 仍能工作，只返回 `extraction_status=unavailable`。

推荐本地 `.env`：

```env
USE_MOCK_AGENT=true
AGENT_TIMEOUT_SECONDS=60
AGENT_MAX_CONCURRENCY=2
MAX_UPLOAD_BYTES=5242880
ALLOWED_ORIGINS=http://localhost:5173
REAL_AGENT_CALLABLE=agent:analyze_url
```

切换真实 Agent 前，需由 Agent 负责人提供并验证 V2 callable；不要把真实 API key 提交到 Git。

### 8.2 启动和检查

```bash
cd backend
../.venv/bin/uvicorn app.main:app --reload --port 8000
curl http://127.0.0.1:8000/api/health
```

OpenAPI 地址为 `http://127.0.0.1:8000/docs`。前端、Agent 和沙箱的依赖安装/联调不属于本文的 Backend 配置范围。

## 9. 分支和提交记录

本地 Backend Iteration 2 分支：`feat/backend-api-i2`。

主要提交：

```text
3a921e9 chore(backend): initialize iteration 2 backend branch
a45a986 feat(backend): add iteration 2 contract models
aa5ffa4 feat(backend): add raw payload classification
49615be test(backend): cover malformed URL payload boundary
f053761 feat(backend): add optional OCR image context
dce693b feat(backend): expose iteration 2 QR analysis API
ac20e1d feat(backend): add bounded observation cache
```

每个阶段均先运行定向测试，再运行完整 Backend 回归。最后两个提交在本地已完成，但远端推送受当前 Git 服务器低速网络影响，恢复连接后执行：

```bash
git push origin feat/backend-api-i2
```

## 10. 未完成事项和交接项

- Agent 负责人需要提供真实的 `analyze_payload(payload, image_context, analysis_id)` 实现/适配，并返回冻结的 `AgentResultV2`；
- `match/mismatch` 的语义准确率属于 Agent/E2E，不应计为 Backend classifier 成绩；
- Tesseract 是系统可选依赖，部署镜像需要明确安装策略；
- 当前 cache 是单进程内存 cache，不适用于跨 worker 的共享状态；
- Frontend 类型、展示和联调测试由对应负责人完成；Backend 不修改这些目录。
