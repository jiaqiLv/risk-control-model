# 使用 venv + pip 快速启动指南

本项目已支持使用 Python 标准库 venv 和 pip 进行依赖管理，无需安装 Poetry。

## 📋 前置要求

- Python 3.11 或更高版本
- pip (通常随 Python 安装)

## 🚀 快速开始

### Windows 用户

```powershell
# 方式 1: 使用脚本自动设置 (推荐)
scripts\setup_venv.bat

# 方式 2: 使用 Make (需要安装 Make)
make install-venv-win
```

### Linux/Mac 用户

```bash
# 方式 1: 使用脚本自动设置 (推荐)
chmod +x scripts/setup_venv.sh
./scripts/setup_venv.sh

# 方式 2: 使用 Make
make install-venv
```

## 📦 手动设置步骤

如果脚本无法运行，可以手动执行以下步骤：

```bash
# 1. 创建虚拟环境
python -m venv venv

# 2. 激活虚拟环境
# Windows:
venv\Scripts\activate.bat
# Linux/Mac:
source venv/bin/activate

# 3. 升级 pip
python -m pip install --upgrade pip

# 4. 安装依赖
pip install -r requirements.txt
```

## 🎯 完整启动流程

```bash
# 1. 设置环境并安装依赖
make install-venv        # Linux/Mac
make install-venv-win    # Windows

# 2. 生成 gRPC 代码
python scripts/generate_proto.py

# 3. 创建模拟模型
python scripts/create_mock_model.py

# 4. 启动服务
python -m fraud_model_serving.main
```

或者使用一键初始化：

```bash
make init-dev          # Linux/Mac: 自动完成所有初始化步骤
```

## 🧪 测试服务

在另一个终端窗口：

```bash
# 激活虚拟环境
# Windows:
venv\Scripts\activate.bat
# Linux/Mac:
source venv/bin/activate

# 运行示例客户端
python scripts/example_client.py
```

## 📝 常用命令

```bash
# 激活虚拟环境
venv\Scripts\activate.bat   # Windows
source venv/bin/activate    # Linux/Mac

# 停用虚拟环境
deactivate

# 运行测试
pytest

# 代码格式化
black src/ tests/

# 代码检查
ruff check src/ tests/

# 类型检查
mypy src/
```

## 🔧 依赖说明

主要依赖（`requirements.txt`）：

- **gRPC**: grpcio, grpcio-tools, protobuf
- **深度学习**: torch, torch-geometric, pyg-lib
- **配置**: pydantic, pydantic-settings
- **日志**: structlog
- **监控**: prometheus-client

## ⚠️ 注意事项

1. **PyTorch Geometric 安装**: 某些系统可能需要先安装 CUDA 工具包
2. **虚拟环境**: 确保每次使用前都激活虚拟环境
3. **Python 版本**: 必须使用 Python 3.11+

## 🐛 故障排除

### 问题 1: pip 安装 torch-geometric 失败

**解决方案**: 使用官方推荐的安装命令

```bash
# 先安装 PyTorch
pip install torch==2.1.0

# 然后安装 PyTorch Geometric
pip install pyg-lib torch-scatter torch-sparse torch-geometric -f https://data.pyg.org/whl/torch-2.1.0+cu118.html
```

### 问题 2: 找不到 Python 命令

**解决方案**:
- Windows: 使用 `py` 或 `python3` 替代 `python`
- 确保 Python 已安装并添加到 PATH

### 问题 3: 虚拟环境激活失败

**解决方案**:
- Windows PowerShell 可能需要修改执行策略: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`
- 或者使用命令提示符 (CMD) 而非 PowerShell

## 📚 更多信息

- 完整文档: `README.md`
- Java 集成指南: `docs/JAVA_INTEGRATION.md`
- 项目架构: `docs/PROJECT_STRUCTURE.md`
