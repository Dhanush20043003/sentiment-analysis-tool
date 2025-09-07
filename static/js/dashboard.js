document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'))
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl)
    });
    
    // Form submission handlers
    document.getElementById('analysis-form').addEventListener('submit', function(e) {
        e.preventDefault();
        const text = document.getElementById('text-input').value.trim();
        
        if (!text) {
            showAlert('Please enter some text to analyze.', 'warning');
            return;
        }
        
        analyzeText(text);
    });
    
    document.getElementById('batch-analysis-form').addEventListener('submit', function(e) {
        e.preventDefault();
        const fileInput = document.getElementById('file-input');
        const file = fileInput.files[0];
        
        if (!file) {
            showAlert('Please select a file to upload.', 'warning');
            return;
        }
        
        analyzeBatch(file);
    });
    
    // Clear results when input changes
    document.getElementById('text-input').addEventListener('input', function() {
        hideResults();
    });
    
    document.getElementById('file-input').addEventListener('change', function() {
        hideResults();
    });
});

function analyzeText(text) {
    showLoading('single');
    hideResults();
    
    fetch('/analyze', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: new URLSearchParams({
            'text': text
        })
    })
    .then(response => {
        if (!response.ok) {
            throw new Error('Network response was not ok');
        }
        return response.json();
    })
    .then(data => {
        hideLoading('single');
        displayResults(data);
    })
    .catch(error => {
        hideLoading('single');
        console.error('Error:', error);
        showAlert('An error occurred while analyzing the text. Please try again.', 'danger');
    });
}

function analyzeBatch(file) {
    showLoading('batch');
    hideResults();
    
    const formData = new FormData();
    formData.append('file', file);
    
    fetch('/batch_analyze', {
        method: 'POST',
        body: formData
    })
    .then(response => {
        if (!response.ok) {
            throw new Error('Network response was not ok');
        }
        return response.json();
    })
    .then(data => {
        hideLoading('batch');
        displayBatchResults(data);
    })
    .catch(error => {
        hideLoading('batch');
        console.error('Error:', error);
        showAlert('An error occurred while analyzing the file. Please try again.', 'danger');
    });
}

function displayResults(data) {
    // Display sentiment
    const sentimentElement = document.getElementById('sentiment-result');
    sentimentElement.textContent = data.sentiment;
    
    // Remove all existing classes
    sentimentElement.className = '';
    sentimentElement.classList.add('sentiment-badge');
    
    if (data.sentiment === 'positive') {
        sentimentElement.classList.add('badge-positive');
    } else if (data.sentiment === 'negative') {
        sentimentElement.classList.add('badge-negative');
    } else {
        sentimentElement.classList.add('badge-neutral');
    }
    
    // Display confidence
    document.getElementById('confidence-value').textContent = 
        (data.confidence * 100).toFixed(2) + '%';
    
    // Display chart
    Plotly.newPlot('probability-chart', JSON.parse(data.chart));
    
    // Display probability bars
    const probabilityBars = document.getElementById('probability-bars');
    probabilityBars.innerHTML = '';
    
    for (const [sentiment, probability] of Object.entries(data.probabilities)) {
        const barContainer = document.createElement('div');
        barContainer.className = 'mb-3';
        
        const label = document.createElement('div');
        label.className = 'd-flex justify-content-between mb-1';
        label.innerHTML = `
            <span>${sentiment.charAt(0).toUpperCase() + sentiment.slice(1)}</span>
            <span>${(probability * 100).toFixed(2)}%</span>
        `;
        
        const progress = document.createElement('div');
        progress.className = 'progress';
        
        const progressBar = document.createElement('div');
        progressBar.className = 'progress-bar';
        progressBar.style.width = `${probability * 100}%`;
        progressBar.setAttribute('role', 'progressbar');
        progressBar.setAttribute('aria-valuenow', probability * 100);
        progressBar.setAttribute('aria-valuemin', 0);
        progressBar.setAttribute('aria-valuemax', 100);
        
        if (sentiment === 'positive') {
            progressBar.classList.add('bg-success');
        } else if (sentiment === 'negative') {
            progressBar.classList.add('bg-danger');
        } else {
            progressBar.classList.add('bg-warning');
        }
        
        progress.appendChild(progressBar);
        barContainer.appendChild(label);
        barContainer.appendChild(progress);
        
        probabilityBars.appendChild(barContainer);
    }
    
    // Show result card
    document.getElementById('result-card').style.display = 'block';
}

function displayBatchResults(data) {
    // Display chart
    Plotly.newPlot('batch-chart', JSON.parse(data.chart));
    
    // Display results table
    const tableBody = document.getElementById('batch-results-table');
    tableBody.innerHTML = '';
    
    data.results.forEach(result => {
        const row = document.createElement('tr');
        
        // Limit text length for display
        const displayText = result.text.length > 50 ? 
            result.text.substring(0, 47) + '...' : result.text;
            
        let sentimentClass = 'sentiment-badge ';
        if (result.sentiment === 'positive') {
            sentimentClass += 'badge-positive';
        } else if (result.sentiment === 'negative') {
            sentimentClass += 'badge-negative';
        } else {
            sentimentClass += 'badge-neutral';
        }
        
        row.innerHTML = `
            <td>${displayText}</td>
            <td><span class="${sentimentClass}">${result.sentiment}</span></td>
            <td>${(result.confidence * 100).toFixed(2)}%</td>
        `;
        
        tableBody.appendChild(row);
    });
    
    // Show batch result card
    document.getElementById('batch-result-card').style.display = 'block';
}

function showLoading(type) {
    if (type === 'single') {
        document.getElementById('single-loading').style.display = 'block';
    } else {
        document.getElementById('batch-loading').style.display = 'block';
    }
}

function hideLoading(type) {
    if (type === 'single') {
        document.getElementById('single-loading').style.display = 'none';
    } else {
        document.getElementById('batch-loading').style.display = 'none';
    }
}

function hideResults() {
    document.getElementById('result-card').style.display = 'none';
    document.getElementById('batch-result-card').style.display = 'none';
}

function showAlert(message, type) {
    // Remove any existing alerts
    const existingAlert = document.getElementById('alert-message');
    if (existingAlert) {
        existingAlert.remove();
    }
    
    const alertDiv = document.createElement('div');
    alertDiv.id = 'alert-message';
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;
    
    document.querySelector('.container').prepend(alertDiv);
    
    // Auto dismiss after 5 seconds
    setTimeout(() => {
        if (alertDiv) {
            const bsAlert = new bootstrap.Alert(alertDiv);
            bsAlert.close();
        }
    }, 5000);
}