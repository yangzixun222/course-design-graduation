# 数据集信息说明

## 数据集名称
NASA C-MAPSS 涡轮发动机退化数据集（Commercial Modular Aero-Propulsion System Simulation）

## 数据集类型
公开数据集（非自建）

## 应用场景
工业设备预测性维护（Predictive Maintenance）—— 基于发动机运行传感器数据，预测剩余使用寿命（RUL, Remaining Useful Life），属于制造智能技术中的设备运维与质量预测场景。

## 来源链接
- 官方下载地址：https://data.nasa.gov/dataset/C-MAPSS-Jet-Engine-Simulated-Data/ht7v-vvpj
- 镜像地址（Kaggle）：https://www.kaggle.com/datasets/behrad3d/nasa-cmaps
- 数据集论文：Saxena, A., Goebel, K., Simon, D., & Eklund, N. (2008). Damage propagation modeling for aircraft engine run-to-failure simulation.

## 数据集版本
v1.0（CMAPSSData，包含4个子数据集：FD001、FD002、FD003、FD004）

## 样本规模
| 子数据集 | 训练引擎数 | 测试引擎数 | 运行条件 | 故障模式 |
|---------|-----------|-----------|---------|---------|
| FD001   | 100       | 100       | 1种     | 1种     |
| FD002   | 260       | 259       | 6种     | 1种     |
| FD003   | 100       | 100       | 1种     | 2种     |
| FD004   | 248       | 249       | 6种     | 2种     |

## 字段说明
数据为空格分隔的文本格式，共26列：
1. `engine_id` — 发动机编号
2. `cycle` — 运行周期（时间步）
3. `op_setting_1` — 运行设置参数1
4. `op_setting_2` — 运行设置参数2
5. `op_setting_3` — 运行设置参数3
6. `sensor_1` ~ `sensor_21` — 21个传感器测量值（温度、压力、转速、流量等）

## 使用说明
1. 完整数据集请从上述链接下载，解压后放置到 `./data/raw/` 目录下
2. 仓库中 `./data/raw/train_FD001_sample.txt` 为FD001的前500行样本数据，用于演示预处理流程
3. 预处理脚本 `src/data_preprocess.py` 可直接处理样本数据，也可处理完整数据集
4. 预处理输出保存至 `./data/processed/` 目录

## 数据隐私说明
本数据集为NASA公开的模拟仿真数据，不包含任何真实个人隐私或企业敏感信息，符合课程设计数据使用规范。
