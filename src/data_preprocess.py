"""
数据预处理脚本
================
功能：对NASA C-MAPSS涡轮发动机退化数据集进行预处理
输入：data/raw/ 目录下的原始数据文件（空格分隔txt格式）
输出：data/processed/ 目录下的预处理后数据文件

预处理步骤：
1. 读取原始数据并添加列名
2. 计算剩余使用寿命（RUL）标签
3. 数据清洗：去除常数列、处理缺失值
4. 特征标准化（Z-score归一化）
5. 按发动机划分训练集/验证集/测试集
6. 生成数据索引文件
"""

import os
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
import json
import warnings
warnings.filterwarnings('ignore')

# ==================== 配置 ====================
RAW_DIR = "./data/raw"
PROCESSED_DIR = "./data/processed"
INPUT_FILE = "train_FD001_sample.txt"  # 默认处理样本数据，可改为完整数据集
RUL_CLIP = 125  # RUL上限裁剪，防止早期RUL过大影响训练

# 列名定义
COLUMN_NAMES = [
    "engine_id", "cycle", "op_setting_1", "op_setting_2", "op_setting_3"
] + [f"sensor_{i}" for i in range(1, 22)]


def load_raw_data(filepath):
    """读取原始空格分隔数据文件"""
    print(f"[1/6] 读取原始数据: {filepath}")
    df = pd.read_csv(filepath, sep=r"\s+", header=None, names=COLUMN_NAMES)
    print(f"  原始数据形状: {df.shape}")
    print(f"  发动机数量: {df['engine_id'].nunique()}")
    print(f"  周期范围: {df['cycle'].min()} ~ {df['cycle'].max()}")
    return df


def compute_rul(df):
    """计算每个发动机在每个周期的剩余使用寿命（RUL）"""
    print("[2/6] 计算RUL标签")
    # 每个发动机的最大周期（即失效时刻）
    max_cycles = df.groupby("engine_id")["cycle"].max().reset_index()
    max_cycles.columns = ["engine_id", "max_cycle"]
    df = df.merge(max_cycles, on="engine_id", how="left")
    # RUL = 最大周期 - 当前周期
    df["RUL"] = df["max_cycle"] - df["cycle"]
    # RUL上限裁剪
    df["RUL"] = df["RUL"].clip(upper=RUL_CLIP)
    df = df.drop(columns=["max_cycle"])
    print(f"  RUL范围: {df['RUL'].min()} ~ {df['RUL'].max()}")
    print(f"  RUL均值: {df['RUL'].mean():.2f}")
    return df


def clean_data(df):
    """数据清洗：去除常数列、处理缺失值"""
    print("[3/6] 数据清洗")
    initial_cols = df.shape[1]
    # 检查缺失值
    missing = df.isnull().sum().sum()
    if missing > 0:
        print(f"  发现 {missing} 个缺失值，进行前向填充")
        df = df.fillna(method="ffill")
    else:
        print("  无缺失值")
    # 去除常数列（标准差为0的列）
    sensor_cols = [c for c in df.columns if c.startswith("sensor_")]
    constant_cols = []
    for col in sensor_cols:
        if df[col].std() == 0:
            constant_cols.append(col)
    if constant_cols:
        print(f"  去除常数列: {constant_cols}")
        df = df.drop(columns=constant_cols)
    else:
        print("  无常数列需要去除")
    print(f"  列数变化: {initial_cols} -> {df.shape[1]}")
    return df


def normalize_features(df):
    """特征标准化（Z-score归一化）"""
    print("[4/6] 特征标准化")
    feature_cols = [
        c for c in df.columns
        if c not in ["engine_id", "cycle", "RUL"]
    ]
    scaler = StandardScaler()
    df[feature_cols] = scaler.fit_transform(df[feature_cols])
    # 保存scaler参数供后续使用
    scaler_params = {
        "feature_cols": feature_cols,
        "mean": {col: float(scaler.mean_[i]) for i, col in enumerate(feature_cols)},
        "std": {col: float(scaler.scale_[i]) for i, col in enumerate(feature_cols)}
    }
    with open(os.path.join(PROCESSED_DIR, "scaler_params.json"), "w", encoding="utf-8") as f:
        json.dump(scaler_params, f, ensure_ascii=False, indent=2)
    print(f"  标准化特征数: {len(feature_cols)}")
    print(f"  scaler参数已保存: scaler_params.json")
    return df


def split_dataset(df):
    """按发动机划分训练集/验证集/测试集"""
    print("[5/6] 划分数据集")
    engine_ids = df["engine_id"].unique()
    # 按发动机ID划分，避免同一发动机数据出现在多个集合
    train_ids, temp_ids = train_test_split(
        engine_ids, test_size=0.4, random_state=42
    )
    val_ids, test_ids = train_test_split(
        temp_ids, test_size=0.5, random_state=42
    )
    train_df = df[df["engine_id"].isin(train_ids)]
    val_df = df[df["engine_id"].isin(val_ids)]
    test_df = df[df["engine_id"].isin(test_ids)]
    print(f"  训练集: {len(train_df)} 条记录, {len(train_ids)} 台发动机")
    print(f"  验证集: {len(val_df)} 条记录, {len(val_ids)} 台发动机")
    print(f"  测试集: {len(test_df)} 条记录, {len(test_ids)} 台发动机")
    return train_df, val_df, test_df, train_ids, val_ids, test_ids


def save_processed_data(train_df, val_df, test_df, train_ids, val_ids, test_ids):
    """保存预处理后的数据和索引文件"""
    print("[6/6] 保存预处理结果")
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    # 保存数据文件
    train_df.to_csv(os.path.join(PROCESSED_DIR, "train.csv"), index=False)
    val_df.to_csv(os.path.join(PROCESSED_DIR, "val.csv"), index=False)
    test_df.to_csv(os.path.join(PROCESSED_DIR, "test.csv"), index=False)
    # 保存数据索引文件
    index_info = {
        "dataset": "NASA C-MAPSS FD001 (sample)",
        "total_records": int(len(train_df) + len(val_df) + len(test_df)),
        "total_engines": int(len(train_ids) + len(val_ids) + len(test_ids)),
        "features": list(train_df.columns),
        "target": "RUL",
        "splits": {
            "train": {
                "records": int(len(train_df)),
                "engines": train_ids.tolist(),
                "file": "train.csv"
            },
            "val": {
                "records": int(len(val_df)),
                "engines": val_ids.tolist(),
                "file": "val.csv"
            },
            "test": {
                "records": int(len(test_df)),
                "engines": test_ids.tolist(),
                "file": "test.csv"
            }
        },
        "preprocessing_steps": [
            "读取原始空格分隔数据并添加列名",
            "计算剩余使用寿命(RUL)标签，上限裁剪至125",
            "缺失值前向填充，去除常数列传感器",
            "Z-score标准化所有特征列",
            "按发动机ID划分训练/验证/测试集(60%/20%/20%)"
        ],
        "rul_clip": RUL_CLIP
    }
    with open(os.path.join(PROCESSED_DIR, "data_index.json"), "w", encoding="utf-8") as f:
        json.dump(index_info, f, ensure_ascii=False, indent=2)
    print(f"  训练集已保存: train.csv")
    print(f"  验证集已保存: val.csv")
    print(f"  测试集已保存: test.csv")
    print(f"  数据索引已保存: data_index.json")
    return index_info


def main():
    print("=" * 60)
    print("数据预处理开始")
    print("=" * 60)
    # 确保输出目录存在
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    # 输入文件路径
    input_path = os.path.join(RAW_DIR, INPUT_FILE)
    if not os.path.exists(input_path):
        print(f"错误: 输入文件不存在 {input_path}")
        print("请先下载数据集并放置到 data/raw/ 目录")
        return
    # 执行预处理流程
    df = load_raw_data(input_path)
    df = compute_rul(df)
    df = clean_data(df)
    df = normalize_features(df)
    train_df, val_df, test_df, train_ids, val_ids, test_ids = split_dataset(df)
    index_info = save_processed_data(
        train_df, val_df, test_df, train_ids, val_ids, test_ids
    )
    print("=" * 60)
    print("数据预处理完成!")
    print(f"输出目录: {os.path.abspath(PROCESSED_DIR)}")
    print("=" * 60)


if __name__ == "__main__":
    main()
