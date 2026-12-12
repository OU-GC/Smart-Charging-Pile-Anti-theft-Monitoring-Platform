// Dashboard: start the face recognition service and poll its result
let pollingInterval;

function startService() {
    // User ID from the hidden input on the page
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
            // Service started: begin polling for results
            startPollingRecognitionResult();
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('啟動服務失敗');
    });
}

function startPollingRecognitionResult() {
    // Poll once per second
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
            // No face yet (grey)
            resultElement.textContent = '尚未有辨識結果';
            resultElement.style.backgroundColor = '#333';
        } else if (data.result === "Unknown Face" && data.gunmove_result === "move") {
            // Stranger unplugging the connector (red)
            resultElement.textContent = '陌生人拔槍警報';
            resultElement.style.backgroundColor = '#f44336';
        } else if (data.result === "Unknown Face") {
            // Stranger approaching (red)
            resultElement.textContent = '陌生人接近';
            resultElement.style.backgroundColor = '#f44336';
        } else if (data.result === userId) {
            // Owner recognized (green)
            resultElement.textContent = `車主 ${userId} 本人接近`;
            resultElement.style.backgroundColor = '#4CAF50';
        }
    })
    .catch(error => {
        console.error('Error:', error);
    });
}
