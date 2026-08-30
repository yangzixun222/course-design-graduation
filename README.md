# 基于传感器数据的工业设备预测性维护系统

> 《制造智能技术》课程设计项目

## 一、项目简介

### 1.1 选题背景
在现代制造业中，设备意外故障会导致生产停滞、维修成本增加和安全隐患。预测性维护（Predictive Maintenance）通过分析设备运行传感器数据，提前预测设备剩余使用寿命（RUL, Remaining Useful Life），实现"按需维护"，是制造智能技术的典型应用场景。

### 1.2 项目目标
构建一个B/S架构的工业设备预测性维护系统，基于涡轮发动机运行传感器数据，实现：
- 设备健康状态实时监测与可视化
- 剩余使用寿命（RUL）智能预测
- 维护决策建议生成
- 历史数据查询与趋势分析

### 1.3 应用场景
航空发动机、工业汽轮机、风力发电机组等旋转机械的预测性维护。

---

## 二、技术方案

### 2.1 系统架构（B/S）
```
┌─────────────────────────────────────────────────┐
│                   前端 (Browser)                 │
│   ECharts数据可视化 + 设备监控仪表盘 + 预测结果展示  │
└────────────────────┬────────────────────────────┘
                     │ HTTP/REST API
┌────────────────────▼────────────────────────────┐
│                   后端 (Server)                  │
│   Flask Web框架 + 业务逻辑 + 模型推理接口          │
└─────────┬───────────────────┬───────────────────┘
          │                   │
┌─────────▼─────────┐ ┌───────▼───────────────────┐
│    数据库 (SQLite) │ │    算法模块 (AI Model)     │
│  设备信息/传感器   │ │  数据预处理 + RUL预测模型   │
│  数据/预测记录     │ │  (随机森林 / LSTM)         │
└───────────────────┘ └───────────────────────────┘
```

### 2.2 课程技术点映射（≥3项）
| 课程章节技术 | 在项目中的应用 |
|------------|--------------|
| 数据预处理与特征工程 | 传感器数据清洗、缺失值处理、特征标准化、RUL标签构造 |
| 机器学习/深度学习 | 随机森林回归、LSTM时序模型用于剩余使用寿命预测 |
| 数据可视化 | ECharts实现传感器趋势图、健康度仪表盘、预测结果展示 |
| 数据库技术 | SQLite存储设备档案、传感器历史数据、预测记录 |

### 2.3 技术栈
- **前端**：HTML + CSS + JavaScript + ECharts
- **后端**：Python + Flask
- **数据库**：SQLite
- **算法**：scikit-learn（随机森林）、可选TensorFlow/PyTorch（LSTM）
- **数据处理**：NumPy + Pandas

---

## 三、数据集说明

### 3.1 数据集来源
本项目使用 **NASA C-MAPSS 涡轮发动机退化数据集**，为公开数据集。

- **官方下载地址**：https://data.nasa.gov/dataset/C-MAPSS-Jet-Engine-Simulated-Data/ht7v-vvpj
- **Kaggle镜像地址**：https://www.kaggle.com/datasets/behrad3d/nasa-cmaps
- **详细说明文档**：[data/dataset_info.md](data/dataset_info.md)

### 3.2 数据集简介
C-MAPSS（Commercial Modular Aero-Propulsion System Simulation）是NASA开发的涡轮发动机仿真模型，数据集包含4个子数据集（FD001~FD004），记录了发动机从正常运行到完全失效的全生命周期传感器数据。

| 子数据集 | 训练引擎数 | 测试引擎数 | 运行条件 | 故障模式 |
|---------|-----------|-----------|---------|---------|
| FD001   | 100       | 100       | 1种     | 1种     |
| FD002   | 260       | 259       | 6种     | 1种     |
| FD003   | 100       | 100       | 1种     | 2种     |
| FD004   | 248       | 249       | 6种     | 2种     |

### 3.3 数据字段
每条记录包含26个字段：
- `engine_id`：发动机编号
- `cycle`：运行周期
- `op_setting_1~3`：3个运行设置参数
- `sensor_1~21`：21个传感器测量值（温度、压力、转速、流量等）

### 3.4 仓库数据说明
- `data/raw/train_FD001_sample.txt`：FD001前500行样本数据（10台发动机×50周期），用于演示预处理流程
- 完整数据集请从上述链接下载，解压后放置到 `data/raw/` 目录
- 本数据集为NASA公开仿真数据，**不包含任何个人隐私或企业敏感信息**

---

## 四、数据预处理

### 4.1 预处理程序
预处理脚本：[src/data_preprocess.py](src/data_preprocess.py)

### 4.2 运行方式
```bash
# 安装依赖
pip install -r requirements.txt

# 运行预处理
python src/data_preprocess.py
```

### 4.3 预处理步骤
1. **数据读取**：读取空格分隔的原始txt文件，添加26列列名
2. **RUL标签计算**：按发动机分组，取每个发动机最大周期为失效时刻，`RUL = max_cycle - current_cycle`，并将RUL上限裁剪至125（防止早期RUL过大影响模型训练）
3. **数据清洗**：缺失值前向填充，去除标准差为0的常数列传感器
4. **特征标准化**：对24个特征列（3个运行设置+21个传感器）进行Z-score标准化，保存scaler参数供推理时使用
5. **数据集划分**：按发动机ID划分训练集/验证集/测试集（60%/20%/20%），避免同一发动机数据出现在多个集合导致数据泄露
6. **结果输出**：保存为CSV文件，并生成数据索引文件

### 4.4 预处理输出
输出目录：`data/processed/`

| 文件 | 说明 |
|-----|------|
| `train.csv` | 训练集（6台发动机，300条记录） |
| `val.csv` | 验证集（2台发动机，100条记录） |
| `test.csv` | 测试集（2台发动机，100条记录） |
| `data_index.json` | 数据索引文件，记录数据集划分、特征列表、预处理步骤等元信息 |
| `scaler_params.json` | 标准化器参数，用于模型推理时的特征归一化 |

> 注：以上为样本数据的统计结果。使用完整数据集时，训练集约18000+条记录，覆盖100台发动机。

---

## 五、项目目录结构

```
.
├── README.md                    # 项目说明文档
├── requirements.txt             # Python依赖清单
├── .gitignore                   # Git忽略文件配置
├── data/                        # 数据目录
│   ├── dataset_info.md          # 数据集详细说明
│   ├── raw/                     # 原始数据
│   │   └── train_FD001_sample.txt  # 样本数据（完整数据集自行下载）
│   └── processed/               # 预处理后数据
│       ├── train.csv            # 训练集
│       ├── val.csv              # 验证集
│       ├── test.csv             # 测试集
│       ├── data_index.json      # 数据索引
│       └── scaler_params.json   # 标准化参数
├── src/                         # 源代码目录
│   └── data_preprocess.py       # 数据预处理脚本
├── prompt/                      # AI提示词追溯目录
│   └── prompt_records.json      # AI交互对话记录
├── docs/                        # 文档目录（设计报告等）
└── models/                      # 模型保存目录（后续阶段）
```

---

## 六、AI工具提示词追溯

### 6.1 说明
本项目采用 vibe coding（AI辅助开发）模式，所有与AI工具的交互记录均保存在 `prompt/` 目录下，便于过程追溯和答辩审查。

- **记录文件**：[prompt/prompt_records.json](prompt/prompt_records.json)
- **记录格式**：JSON数组，每条记录包含阶段、时间、使用工具、用户提示词、AI回复、应用场景
- **更新机制**：每个开发阶段结束后及时追加记录，**在AI上下文压缩前完成备份**，确保过程档案完整

### 6.2 已记录阶段
- 阶段一：选题与方案设计
- 阶段二：数据准备（数据集选型、预处理代码编写、项目结构搭建、依赖安装）

---

## 七、进度安排

| 阶段 | 时间 | 内容 | 状态 |
|-----|------|------|------|
| 阶段一 | D1-D2 | 动员、工具配置、vibe coding学习、选题调研 | ✅ 完成 |
| 阶段二 | D3-D5 | 选题与方案设计，技术映射表、架构草图 | ✅ 完成 |
| **阶段三** | **D6** | **数据资源整理（数据集、预处理、prompt追溯）** | **✅ 本阶段完成** |
| 阶段四 | D7-D8 | 系统详细开发（前后端、数据库、算法模块） | ⏳ 待开始 |
| 阶段五 | D9 | 集成调试，撰写设计报告 | ⏳ 待开始 |
| 阶段六 | D10 | 演示视频录制、答辩PPT、答辩 | ⏳ 待开始 |

---

## 八、运行环境

- **操作系统**：Windows / Linux / macOS
- **Python版本**：Python 3.8+
- **依赖安装**：`pip install -r requirements.txt`
- **浏览器**：Chrome / Edge（用于访问前端页面）

---

## 九、Git提交规范

本项目采用小步提交策略，每次提交对应一个明确的开发动作，提交信息格式：
```
<阶段>: <具体动作>

示例：
数据准备: 添加C-MAPSS数据集说明文档
数据准备: 完成数据预处理脚本并生成处理后数据
数据准备: 创建prompt目录并添加AI交互记录
```

---

## 十、参考资料

1. Saxena, A., Goebel, K., Simon, D., & Eklund, N. (2008). *Damage propagation modeling for aircraft engine run-to-failure simulation*. IEEE International Conference on Prognostics and Health Management.
2. NASA C-MAPSS数据集官方页面：https://data.nasa.gov/dataset/C-MAPSS-Jet-Engine-Simulated-Data/ht7v-vvpj
3. 《制造智能技术基础》课程教材
4. scikit-learn官方文档：https://scikit-learn.org/
5. Flask官方文档：https://flask.palletsprojects.com/
