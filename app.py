"""
Flask后端服务
================
功能：提供预测性维护系统的Web API和页面服务
接口：
- GET /                      前端仪表盘页面
- GET /api/engines           获取设备列表
- GET /api/engine/<id>       获取设备详情
- GET /api/sensor/<id>       获取传感器历史数据
- GET /api/predict/<id>      执行RUL预测
- GET /api/predictions/<id>  获取预测历史
- GET /api/dashboard         仪表盘统计数据
- POST /api/maintenance      提交维护记录
"""

import os
import sys
import json
import pickle
import numpy as np
import pandas as pd
from datetime import datetime
from flask import Flask, render_template, request, jsonify

# 添加src目录到路径
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))
from database import (
    init_db, get_engine_list, get_sensor_history,
    get_latest_prediction, get_prediction_history,
    insert_prediction, insert_engine, insert_sensor_data
)

app = Flask(__name__, template_folder="templates", static_folder="static")

# 全局模型
model = None
feature_cols = None
MODEL_PATH = "./models/rul_model.pkl"


def load_model():
    """加载训练好的模型"""
    global model, feature_cols
    if os.path.exists(MODEL_PATH):
        with open(MODEL_PATH, "rb") as f:
            data = pickle.load(f)
            model = data["model"]
            feature_cols = data["feature_cols"]
        print(f"模型加载成功: {MODEL_PATH}")
    else:
        print("警告: 模型文件不存在，请先运行 src/model_train.py")


def calculate_health_score(rul, max_rul=125):
    """根据RUL计算健康度分数（0-100）"""
    score = max(0, min(100, (rul / max_rul) * 100))
    return round(score, 1)


def get_maintenance_priority(rul):
    """根据RUL确定维护优先级"""
    if rul <= 20:
        return "紧急"
    elif rul <= 50:
        return "高"
    elif rul <= 80:
        return "中"
    else:
        return "低"


@app.route("/")
def index():
    """首页 - 设备监控仪表盘"""
    engines = get_engine_list()
    return render_template("index.html", engines=engines)


@app.route("/api/engines")
def api_engines():
    """获取所有设备列表"""
    engines = get_engine_list()
    return jsonify({"code": 0, "data": engines, "count": len(engines)})


@app.route("/api/engine/<int:engine_id>")
def api_engine_detail(engine_id):
    """获取设备详情"""
    engines = get_engine_list()
    engine = next((e for e in engines if e["id"] == engine_id), None)
    if not engine:
        return jsonify({"code": 404, "msg": "设备不存在"}), 404
    sensor_data = get_sensor_history(engine_id, limit=50)
    latest_pred = get_latest_prediction(engine_id)
    return jsonify({
        "code": 0,
        "data": {
            "engine": engine,
            "latest_sensor": sensor_data[-1] if sensor_data else None,
            "latest_prediction": latest_pred
        }
    })


@app.route("/api/sensor/<int:engine_id>")
def api_sensor(engine_id):
    """获取传感器历史数据"""
    limit = request.args.get("limit", 100, type=int)
    data = get_sensor_history(engine_id, limit=limit)
    return jsonify({"code": 0, "data": data, "count": len(data)})


@app.route("/api/predict/<int:engine_id>")
def api_predict(engine_id):
    """执行RUL预测"""
    global model
    if model is None:
        return jsonify({"code": 500, "msg": "模型未加载，请先训练模型"}), 500

    sensor_data = get_sensor_history(engine_id, limit=10)
    if not sensor_data:
        return jsonify({"code": 404, "msg": "无传感器数据"}), 404

    # 取最新一条数据进行预测
    latest = sensor_data[-1]
    cycle = latest["cycle"]

    # 构造特征向量
    feature_values = []
    for col in feature_cols:
        if col in latest and latest[col] is not None:
            feature_values.append(float(latest[col]))
        else:
            feature_values.append(0.0)

    X = np.array(feature_values).reshape(1, -1)
    predicted_rul = float(model.predict(X)[0])
    predicted_rul = max(0, round(predicted_rul, 1))

    health_score = calculate_health_score(predicted_rul)
    priority = get_maintenance_priority(predicted_rul)

    # 保存预测记录
    insert_prediction(engine_id, cycle, predicted_rul, health_score, priority)

    return jsonify({
        "code": 0,
        "data": {
            "engine_id": engine_id,
            "cycle": cycle,
            "predicted_rul": predicted_rul,
            "health_score": health_score,
            "maintenance_priority": priority,
            "prediction_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    })


@app.route("/api/predictions/<int:engine_id>")
def api_predictions(engine_id):
    """获取预测历史"""
    limit = request.args.get("limit", 50, type=int)
    data = get_prediction_history(engine_id, limit=limit)
    return jsonify({"code": 0, "data": data, "count": len(data)})


@app.route("/api/dashboard")
def api_dashboard():
    """仪表盘统计数据"""
    engines = get_engine_list()
    total_engines = len(engines)
    total_cycles = sum(e.get("total_cycles", 0) for e in engines)

    # 统计各状态设备数
    status_count = {"正常": 0, "预警": 0, "紧急": 0}
    predictions_summary = []
    for engine in engines:
        pred = get_latest_prediction(engine["id"])
        if pred:
            if pred["predicted_rul"] <= 20:
                status_count["紧急"] += 1
            elif pred["predicted_rul"] <= 50:
                status_count["预警"] += 1
            else:
                status_count["正常"] += 1
            predictions_summary.append({
                "engine_code": engine["engine_code"],
                "rul": pred["predicted_rul"],
                "health": pred["health_score"],
                "priority": pred["maintenance_priority"]
            })
        else:
            status_count["正常"] += 1

    return jsonify({
        "code": 0,
        "data": {
            "total_engines": total_engines,
            "total_cycles": total_cycles,
            "status_count": status_count,
            "predictions": predictions_summary
        }
    })


@app.route("/api/maintenance", methods=["POST"])
def api_maintenance():
    """提交维护记录"""
    data = request.get_json()
    engine_id = data.get("engine_id")
    action = data.get("action", "例行维护")
    reason = data.get("reason", "")
    operator = data.get("operator", "系统管理员")

    if not engine_id:
        return jsonify({"code": 400, "msg": "缺少engine_id"}), 400

    from database import get_connection
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO maintenance_logs (engine_id, action, reason, operator)
        VALUES (?, ?, ?, ?)
    """, (engine_id, action, reason, operator))
    conn.commit()
    conn.close()

    return jsonify({"code": 0, "msg": "维护记录已提交"})


def init_sample_data():
    """初始化示例数据（从预处理CSV导入）"""
    csv_path = "./data/processed/train.csv"
    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
        for engine_code in df["engine_id"].unique():
            eng_id = insert_engine(f"ENG-{int(engine_code):03d}")
            eng_df = df[df["engine_id"] == engine_code]
            for _, row in eng_df.iterrows():
                sensor_vals = [float(row.get(f"sensor_{i}", 0)) for i in range(1, 22)]
                insert_sensor_data(eng_id, int(row["cycle"]), sensor_vals)
        print("示例数据导入完成")


if __name__ == "__main__":
    # 初始化数据库
    if not os.path.exists("./data/predictive_maintenance.db"):
        init_db()
        init_sample_data()
    # 加载模型
    load_model()
    # 启动服务
    print("=" * 60)
    print("工业设备预测性维护系统启动")
    print("访问地址: http://127.0.0.1:5000")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5000, debug=True)
