// 全局变量
let currentEngineId = null;
let sensorChart = null;
let rulChart = null;

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    updateTime();
    setInterval(updateTime, 1000);
    initCharts();
    loadDashboard();
});

// 更新时间
function updateTime() {
    const now = new Date();
    document.getElementById('currentTime').textContent =
        now.toLocaleString('zh-CN');
}

// 初始化图表
function initCharts() {
    sensorChart = echarts.init(document.getElementById('sensorChart'));
    rulChart = echarts.init(document.getElementById('rulChart'));
    window.addEventListener('resize', function() {
        sensorChart.resize();
        rulChart.resize();
    });
}

// 加载仪表盘数据
function loadDashboard() {
    fetch('/api/dashboard')
        .then(r => r.json())
        .then(res => {
            if (res.code === 0) {
                const d = res.data;
                document.getElementById('totalEngines').textContent = d.total_engines;
                document.getElementById('normalCount').textContent = d.status_count['正常'] || 0;
                document.getElementById('warningCount').textContent = d.status_count['预警'] || 0;
                document.getElementById('urgentCount').textContent = d.status_count['紧急'] || 0;
            }
        })
        .catch(e => console.error('加载仪表盘失败:', e));

    loadEngineList();
}

// 加载设备列表
function loadEngineList() {
    fetch('/api/engines')
        .then(r => r.json())
        .then(res => {
            if (res.code === 0) {
                renderEngineList(res.data);
            }
        })
        .catch(e => {
            document.getElementById('engineList').innerHTML =
                '<div class="loading">加载失败，请确保后端服务已启动</div>';
        });
}

// 渲染设备列表
function renderEngineList(engines) {
    const container = document.getElementById('engineList');
    if (engines.length === 0) {
        container.innerHTML = '<div class="loading">暂无设备数据</div>';
        return;
    }
    container.innerHTML = engines.map(eng => {
        let statusClass = 'normal';
        let statusText = '正常';
        if (eng.status === '预警') { statusClass = 'warning'; statusText = '预警'; }
        if (eng.status === '紧急') { statusClass = 'urgent'; statusText = '紧急'; }
        return `
            <div class="engine-item ${statusClass}" onclick="selectEngine(${eng.id}, '${eng.engine_code}')" id="engine-${eng.id}">
                <div class="engine-code">${eng.engine_code}</div>
                <div class="engine-meta">
                    <span>${eng.engine_type}</span>
                    <span class="engine-status status-${statusClass}">${statusText}</span>
                </div>
            </div>
        `;
    }).join('');
}

// 选择设备
function selectEngine(id, code) {
    currentEngineId = id;
    document.getElementById('detailTitle').textContent = `设备详情 - ${code}`;

    // 高亮选中项
    document.querySelectorAll('.engine-item').forEach(el => el.classList.remove('active'));
    document.getElementById(`engine-${id}`).classList.add('active');

    loadEngineDetail(id);
    loadSensorData(id);
    loadPredictionHistory(id);
}

// 加载设备详情
function loadEngineDetail(id) {
    fetch(`/api/engine/${id}`)
        .then(r => r.json())
        .then(res => {
            if (res.code === 0) {
                renderEngineDetail(res.data);
            }
        })
        .catch(e => console.error('加载设备详情失败:', e));
}

// 渲染设备详情
function renderEngineDetail(data) {
    const eng = data.engine;
    const pred = data.latest_prediction;
    const sensor = data.latest_sensor;

    let rulText = '暂无预测';
    let healthText = '-';
    let priorityText = '-';
    let healthColor = '#4caf50';
    let healthPercent = 100;

    if (pred) {
        rulText = pred.predicted_rul + ' 周期';
        healthText = pred.health_score + '%';
        priorityText = pred.maintenance_priority;
        healthPercent = pred.health_score;
        if (pred.health_score < 30) healthColor = '#f44336';
        else if (pred.health_score < 60) healthColor = '#ff9800';
    }

    document.getElementById('detailContent').innerHTML = `
        <div class="detail-grid">
            <div class="detail-item">
                <div class="detail-label">设备编号</div>
                <div class="detail-value">${eng.engine_code}</div>
            </div>
            <div class="detail-item">
                <div class="detail-label">设备类型</div>
                <div class="detail-value" style="font-size:16px;">${eng.engine_type}</div>
            </div>
            <div class="detail-item">
                <div class="detail-label">运行状态</div>
                <div class="detail-value" style="font-size:16px;color:#4caf50;">${eng.status}</div>
            </div>
            <div class="detail-item">
                <div class="detail-label">预测剩余寿命(RUL)</div>
                <div class="detail-value" style="color:#4fc3f7;">${rulText}</div>
            </div>
            <div class="detail-item">
                <div class="detail-label">健康度</div>
                <div class="detail-value">${healthText}</div>
                <div class="health-bar">
                    <div class="health-fill" style="width:${healthPercent}%;background:${healthColor};"></div>
                </div>
            </div>
            <div class="detail-item">
                <div class="detail-label">维护优先级</div>
                <div class="detail-value" style="font-size:16px;color:${priorityText==='紧急'?'#f44336':priorityText==='高'?'#ff9800':'#4caf50'}">${priorityText}</div>
            </div>
        </div>
        <div class="detail-item" style="margin-top:16px;">
            <div class="detail-label">最新传感器数据（周期 ${sensor ? sensor.cycle : '-'}）</div>
            <div style="display:grid;grid-template-columns:repeat(7,1fr);gap:8px;margin-top:10px;font-size:12px;">
                ${sensor ? Array.from({length: 8}, (_, i) => {
                    const key = `sensor_${i+1}`;
                    return `<div style="background:rgba(255,255,255,0.05);padding:8px;border-radius:4px;text-align:center;">
                        <div style="color:#8899aa;">S${i+1}</div>
                        <div style="color:#fff;font-weight:bold;">${sensor[key] ? sensor[key].toFixed(2) : '-'}</div>
                    </div>`;
                }).join('') : '暂无数据'}
            </div>
        </div>
    `;
}

// 加载传感器数据并绘图
function loadSensorData(id) {
    fetch(`/api/sensor/${id}?limit=50`)
        .then(r => r.json())
        .then(res => {
            if (res.code === 0) {
                renderSensorChart(res.data);
            }
        })
        .catch(e => console.error('加载传感器数据失败:', e));
}

// 渲染传感器趋势图
function renderSensorChart(data) {
    const cycles = data.map(d => d.cycle);
    const sensors = ['sensor_2', 'sensor_3', 'sensor_4', 'sensor_7', 'sensor_11', 'sensor_15'];
    const colors = ['#4fc3f7', '#4caf50', '#ff9800', '#f44336', '#9c27b0', '#00bcd4'];

    const series = sensors.map((s, i) => ({
        name: s.replace('sensor_', 'S'),
        type: 'line',
        smooth: true,
        symbol: 'none',
        data: data.map(d => d[s] ? parseFloat(d[s].toFixed(3)) : 0),
        lineStyle: { width: 2 },
        itemStyle: { color: colors[i] }
    }));

    sensorChart.setOption({
        tooltip: { trigger: 'axis' },
        legend: { data: sensors.map(s => s.replace('sensor_', 'S')), textStyle: { color: '#8899aa' }, top: 0 },
        grid: { left: '3%', right: '4%', bottom: '3%', top: 40, containLabel: true },
        xAxis: { type: 'category', data: cycles, name: '周期', axisLine: { lineStyle: { color: '#2a3a5a' } }, axisLabel: { color: '#8899aa' } },
        yAxis: { type: 'value', name: '传感器值', axisLine: { lineStyle: { color: '#2a3a5a' } }, axisLabel: { color: '#8899aa' }, splitLine: { lineStyle: { color: '#1a2a4a' } } },
        series: series
    });
}

// 加载预测历史
function loadPredictionHistory(id) {
    fetch(`/api/predictions/${id}?limit=50`)
        .then(r => r.json())
        .then(res => {
            if (res.code === 0) {
                renderRulChart(res.data);
            }
        })
        .catch(e => console.error('加载预测历史失败:', e));
}

// 渲染RUL预测历史图
function renderRulChart(data) {
    const times = data.map(d => d.prediction_time ? d.prediction_time.substring(5, 16) : '');
    const ruls = data.map(d => d.predicted_rul);
    const healths = data.map(d => d.health_score);

    rulChart.setOption({
        tooltip: { trigger: 'axis' },
        legend: { data: ['预测RUL', '健康度(%)'], textStyle: { color: '#8899aa' }, top: 0 },
        grid: { left: '3%', right: '4%', bottom: '3%', top: 40, containLabel: true },
        xAxis: { type: 'category', data: times, name: '时间', axisLine: { lineStyle: { color: '#2a3a5a' } }, axisLabel: { color: '#8899aa' } },
        yAxis: [
            { type: 'value', name: 'RUL', axisLine: { lineStyle: { color: '#2a3a5a' } }, axisLabel: { color: '#8899aa' }, splitLine: { lineStyle: { color: '#1a2a4a' } } },
            { type: 'value', name: '健康度%', max: 100, axisLine: { lineStyle: { color: '#2a3a5a' } }, axisLabel: { color: '#8899aa' }, splitLine: { show: false } }
        ],
        series: [
            { name: '预测RUL', type: 'line', smooth: true, data: ruls, itemStyle: { color: '#4fc3f7' }, areaStyle: { color: 'rgba(79,195,247,0.1)' } },
            { name: '健康度(%)', type: 'line', yAxisIndex: 1, smooth: true, data: healths, itemStyle: { color: '#4caf50' } }
        ]
    });
}

// 执行预测
function doPredict() {
    if (!currentEngineId) {
        alert('请先选择一台设备');
        return;
    }
    const btn = document.getElementById('predictBtn');
    btn.disabled = true;
    btn.textContent = '预测中...';

    fetch(`/api/predict/${currentEngineId}`)
        .then(r => r.json())
        .then(res => {
            btn.disabled = false;
            btn.textContent = '预测RUL';
            if (res.code === 0) {
                showPredictResult(res.data);
                loadEngineDetail(currentEngineId);
                loadPredictionHistory(currentEngineId);
                loadDashboard();
            } else {
                alert('预测失败: ' + res.msg);
            }
        })
        .catch(e => {
            btn.disabled = false;
            btn.textContent = '预测RUL';
            alert('预测请求失败: ' + e.message);
        });
}

// 显示预测结果弹窗
function showPredictResult(data) {
    const priorityColor = data.maintenance_priority === '紧急' ? '#f44336' :
                          data.maintenance_priority === '高' ? '#ff9800' : '#4caf50';
    document.getElementById('predictResult').innerHTML = `
        <div class="predict-row">
            <span class="label">预测剩余寿命(RUL)</span>
            <span class="value" style="color:#4fc3f7;">${data.predicted_rul} 个周期</span>
        </div>
        <div class="predict-row">
            <span class="label">设备健康度</span>
            <span class="value">${data.health_score}%</span>
        </div>
        <div class="predict-row">
            <span class="label">维护优先级</span>
            <span class="value" style="color:${priorityColor};">${data.maintenance_priority}</span>
        </div>
        <div class="predict-row">
            <span class="label">预测时间</span>
            <span class="value" style="font-size:14px;">${data.prediction_time}</span>
        </div>
        <div style="margin-top:16px;padding:12px;background:rgba(79,195,247,0.1);border-radius:6px;font-size:13px;color:#aaddff;">
            建议：${data.maintenance_priority === '紧急' ? '立即安排维护检查，设备可能在短期内发生故障' :
                   data.maintenance_priority === '高' ? '建议在近期安排维护，关注关键传感器变化' :
                   '设备状态良好，按计划进行例行维护即可'}
        </div>
    `;
    document.getElementById('predictModal').style.display = 'flex';
}

// 关闭弹窗
function closeModal() {
    document.getElementById('predictModal').style.display = 'none';
}
