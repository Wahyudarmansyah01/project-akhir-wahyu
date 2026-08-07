/* static/predictor/js/dashboard.js */
document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('filterForm');
    const symbolDisplay = document.getElementById('symbolDisplay');
    const lastPrice = document.getElementById('lastPrice');
    const predictionPrice = document.getElementById('predictionPrice');
    const changePercent = document.getElementById('changePercent');
    const sentimentValue = document.getElementById('sentimentValue');
    const sentimentBadge = document.getElementById('sentimentBadge');

    let priceChart = null;

    // Fungsi untuk memanggil API
    function fetchPrediction(params) {
        const url = '/predict/api/?' + new URLSearchParams(params);
        fetch(url)
            .then(response => response.json())
            .then(data => {
                if (data.error) {
                    alert('Error: ' + data.error);
                    return;
                }
                // Update UI
                symbolDisplay.textContent = data.symbol;
                lastPrice.textContent = '$' + data.last_price.toLocaleString();
                predictionPrice.textContent = '$' + data.prediction.toLocaleString();

                // Perubahan persen
                const change = ((data.prediction - data.last_price) / data.last_price * 100);
                const changeText = change.toFixed(2) + '%';
                changePercent.textContent = changeText;
                changePercent.className = change >= 0 ? 'text-success' : 'text-danger';

                // Sentimen
                sentimentValue.textContent = 'Nilai: ' + data.sentiment;
                let sentimentLabel = 'Netral', badgeClass = 'bg-secondary';
                if (data.sentiment > 0.1) {
                    sentimentLabel = 'Positif';
                    badgeClass = 'bg-success';
                } else if (data.sentiment < -0.1) {
                    sentimentLabel = 'Negatif';
                    badgeClass = 'bg-danger';
                }
                sentimentBadge.textContent = sentimentLabel;
                sentimentBadge.className = 'sentiment-badge ' + badgeClass + ' text-white';

                // Update Chart
                updateChart(data.dates, data.prices, data.prediction);
            })
            .catch(err => console.error(err));
    }

    // Fungsi update chart
    function updateChart(dates, prices, prediction) {
        const ctx = document.getElementById('priceChart').getContext('2d');
        if (priceChart) priceChart.destroy();

        // Tambahkan titik prediksi di akhir
        const chartLabels = [...dates, 'Prediksi (H+1)'];
        const chartPrices = [...prices, prediction];

        priceChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: chartLabels,
                datasets: [{
                    label: 'Harga (USD)',
                    data: chartPrices,
                    borderColor: '#f7931a',
                    backgroundColor: 'rgba(247, 147, 26, 0.1)',
                    fill: true,
                    tension: 0.3,
                    pointBackgroundColor: chartPrices.map((_, i) => 
                        i === chartPrices.length - 1 ? '#ff0000' : '#f7931a'
                    ),
                    pointRadius: chartPrices.map((_, i) => 
                        i === chartPrices.length - 1 ? 6 : 2
                    )
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return '$' + context.parsed.y.toFixed(2);
                            }
                        }
                    }
                },
                scales: {
                    x: { display: true, title: { display: true, text: 'Tanggal' } },
                    y: { display: true, title: { display: true, text: 'Harga (USD)' } }
                }
            }
        });
    }

    // Submit form
    form.addEventListener('submit', function(e) {
        e.preventDefault();
        const formData = new FormData(form);
        const params = {
            symbol: formData.get('symbol'),
            days: formData.get('days'),
            source: formData.get('source')
        };
        fetchPrediction(params);
    });

    // Load pertama kali
    const initialParams = {
        symbol: 'BTC-USD',
        days: 90,
        source: 'cryptopanic'
    };
    fetchPrediction(initialParams);
});