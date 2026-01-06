# 项目结构

完整的实时图欺诈检测模型推理服务项目结构。

```
risk-control-model/
│
├── src/fraud_model_serving/          # 主源代码目录
│   ├── __init__.py                   # 包初始化
│   ├── main.py                       # 服务启动入口
│   ├── config.py                     # 配置管理
│   ├── logging.py                    # 日志配置
│   ├── metrics.py                    # Prometheus 指标
│   │
│   ├── grpc/                         # gRPC 相关代码
│   │   ├── __init__.py
│   │   ├── proto/                    # Proto 定义文件
│   │   │   └── model.proto          # gRPC 服务定义
│   │   ├── generated/                # 生成的 Python stubs
│   │   │   ├── __init__.py
│   │   │   ├── model_pb2.py         # Protobuf 消息类
│   │   │   └── model_pb2_grpc.py    # gRPC 服务类
│   │   ├── server.py                 # gRPC 服务器实现
│   │   └── interceptors.py           # gRPC 拦截器
│   │
│   ├── model/                        # 模型相关代码
│   │   ├── __init__.py
│   │   ├── registry.py               # 模型注册与加载
│   │   │
│   │   ├── graphsage/               # GraphSAGE 模型实现
│   │   │   ├── __init__.py
│   │   │   ├── net.py              # 神经网络定义
│   │   │   ├── preprocessor.py     # 子图预处理
│   │   │   └── infer.py            # 推理逻辑
│   │   │
│   │   └── explain/                 # 解释模块
│   │       ├── __init__.py
│   │       └── simple.py           # 简单解释实现
│   │
│   └── utils/                       # 工具函数
│       ├── __init__.py
│       ├── time.py                  # 时间工具
│       ├── hashing.py               # 哈希与节点映射
│       └── validation.py            # 请求校验
│
├── tests/                           # 测试代码
│   ├── test_grpc_predict.py         # gRPC 集成测试
│   ├── test_preprocessor.py         # 预处理器测试
│   └── test_registry.py             # 模型注册测试
│
├── scripts/                         # 辅助脚本
│   ├── generate_proto.py           # 生成 gRPC stubs
│   ├── create_mock_model.py        # 创建模拟模型
│   ├── health_check.py             # 健康检查服务器
│   └── example_client.py           # 示例客户端
│
├── models/                          # 模型文件目录
│   └── graphsage_v1.pth            # 模型检查点（需自行训练）
│
├── docs/                            # 文档
│   ├── QUICKSTART.md               # 快速开始指南
│   └── JAVA_INTEGRATION.md         # Java 集成指南
│
├── pyproject.toml                  # 项目配置与依赖
├── README.md                       # 项目说明
├── LICENSE                         # MIT 许可证
├── Dockerfile                      # Docker 镜像定义
├── docker-compose.yml              # Docker Compose 配置
├── Makefile                        # 快捷命令
├── .env.example                    # 环境变量示例
├── .dockerignore                   # Docker 忽略文件
└── .gitignore                      # Git 忽略文件
```

## 核心模块说明

### 1. gRPC Server (`grpc/server.py`)
- 实现 `ModelServingServicer`
- 处理 `Predict` 和 `BatchPredict` 请求
- 请求校验、模型推理、响应生成

### 2. GraphSAGE Model (`model/graphsage/`)
- **net.py**: 神经网络架构定义
- **preprocessor.py**: 将 gRPC 子图转换为 PyG Data 对象
- **infer.py**: 推理逻辑（打分、决策、解释）

### 3. Model Registry (`model/registry.py`)
- 模型版本管理
- 模型加载与缓存（LRU）
- 热加载支持

### 4. Explanation (`model/explain/simple.py`)
- 特征重要性分析
- 可疑邻居识别
- 启发式贡献度计算

### 5. Configuration (`config.py`)
- 基于 Pydantic 的配置管理
- 环境变量支持
- 类型安全的配置项

### 6. Observability
- **logging.py**: 结构化日志（structlog）
- **metrics.py**: Prometheus 指标
- **interceptors.py**: 请求/响应日志与错误追踪

## 数据流

```
gRPC Request
    ↓
Validation (utils/validation.py)
    ↓
Preprocessing (model/graphsage/preprocessor.py)
    ↓
Model Inference (model/graphsage/infer.py)
    ↓
Decision (score → decision)
    ↓
Explanation (if need_explain=true)
    ↓
gRPC Response
```

## 扩展点

### 添加新模型

1. 在 `model/` 下创建新目录，如 `model/gat/`
2. 实现 `net.py`, `preprocessor.py`, `infer.py`
3. 在 `model/registry.py` 中注册新模型
4. 更新配置文件添加模型参数

### 添加新的解释方法

1. 在 `model/explain/` 下创建新文件
2. 实现解释函数，输入预测上下文，输出解释结果
3. 在 `model/graphsage/infer.py` 中调用新方法

### 添加新的指标

1. 在 `metrics.py` 中定义新指标
2. 在适当的处理位置记录指标
3. 指标会自动暴露在 `/metrics` 端点

## 依赖关系

```
main.py
  ├─> config.py
  ├─> logging.py
  ├─> grpc/server.py
  │     ├─> model/registry.py
  │     │     └─> model/graphsage/infer.py
  │     │           ├─> model/graphsage/net.py
  │     │           └─> model/graphsage/preprocessor.py
  │     └─> model/explain/simple.py
  ├─> grpc/interceptors.py
  ├─> metrics.py
  └─> utils/
        ├─> validation.py
        ├─> time.py
        └─> hashing.py
```

## 接口契约

### gRPC 服务定义

```protobuf
service ModelServing {
  rpc Predict(PredictRequest) returns (PredictResponse);
  rpc BatchPredict(BatchPredictRequest) returns (BatchPredictResponse);
}
```

### 请求示例

```python
PredictRequest(
    request_id="req-123",
    model_version="v1",
    subject=(type="USER", id="user_123"),
    subgraph=(nodes=[...], edges=[...]),
    features=[(name, value, dtype), ...],
    need_explain=True
)
```

### 响应示例

```python
PredictResponse(
    request_id="req-123",
    score=0.75,
    decision=REVIEW,
    explain=(top_features=[...], suspicious_neighbors=[...])
)
```

## 配置项

主要环境变量（`.env` 文件）：

```bash
# 服务端口
GRPC_PORT=50051
METRICS_PORT=8000

# 模型配置
DEFAULT_MODEL_VERSION=v1
MODEL_DIR=models

# 阈值
DEFAULT_REJECT_THRESHOLD=0.85
DEFAULT_REVIEW_THRESHOLD=0.70

# 日志
LOG_LEVEL=INFO
LOG_FORMAT=json
```

## 部署架构

```
┌─────────────┐
│ Java Client │
└──────┬──────┘
       │ gRPC
       ↓
┌─────────────────┐
│ Docker Container│
│                 │
│  gRPC Server    │ ← Port 50051
│  ┌───────────┐  │
│  │ Model     │  │
│  │ Registry │  │
│  └───────────┘  │
│                 │
│  HTTP Server    │ ← Port 8000
│  /metrics       │
│  /health        │
└─────────────────┘
```

## 测试覆盖

- **test_preprocessor.py**: 测试子图到 PyG Data 的转换
- **test_registry.py**: 测试模型加载与缓存
- **test_grpc_predict.py**: 测试完整的 gRPC 预测流程

## 性能考虑

- 模型缓存减少加载时间
- 双向边构建支持
- 批量预测减少开销
- 连接池重用
- Prometheus 指标监控

## 安全考虑

- 输入验证（防止恶意输入）
- 超时控制（防止资源耗尽）
- 子图大小限制（防止DoS）
- 错误消息脱敏
- 日志脱敏（可选）
