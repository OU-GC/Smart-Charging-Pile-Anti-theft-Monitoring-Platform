// 主控台：啟動人臉辨識服務並輪詢辨識結果
let pollingInterval;

function startService() {
    // 從隱藏的 HTML 元素獲取 userId
    const userId = document.getElementById('user-id').value;
    fetch('http://127.0.0.1:5000/start_service', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ user_id: userId }),
    })
    .then(response => response.json())
    .then(data => {
        alert(data.message);
        if (data.message.includes('啟動')) {
            // 如果服務啟動成功，開始不斷獲取辨識結果
            startPollingRecognitionResult();
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('啟動服務失敗');
    });
}

function startPollingRecognitionResult() {
    // 每 1 秒更新一次辨識結果
    pollingInterval = setInterval(fetchRecognitionResult, 1000);
}

function fetchRecognitionResult() {
    const userId = document.getElementById('user-id').value;

    fetch('http://127.0.0.1:5000/get_recognition_result', {
        method: 'GET',
        headers: { 'Content-Type': 'application/json' }
    })
    .then(response => response.json())
    .then(data => {
        const resultElement = document.getElementById('recognition-result');

        if (data.result === "No Face Detected") {
            // 尚未捕獲人臉，保持原背景色
            resultElement.textContent = '尚未有辨識結果';
            resultElement.style.backgroundColor = '#333';
        } else if (data.result === "Unknown" && data.gunmove_result === "move") {
            resultElement.textContent = '陌生人拔槍警報';
            resultElement.style.backgroundColor = '#f44336';
        } else if (data.result === "Unknown") {
            // 沒有辨識結果，顯示「陌生人接近」，背景紅色
            resultElement.textContent = '陌生人接近';
            resultElement.style.backgroundColor = '#f44336';
        } else if (data.result === userId) {
            // 成功辨識為 user_id，背景顯示綠色並顯示對應字樣
            resultElement.textContent = `車主 ${userId} 本人接近`;
            resultElement.style.backgroundColor = '#4CAF50';
        }
    })
    .catch(error => {
        console.error('Error:', error);
    });
}
