const commoditySelect = document.getElementById("commoditySelect");
const periodSelect = document.getElementById("periodSelect");
const checkPriceButton = document.getElementById("checkPriceBtn");

const commodityValue = document.getElementById("commodityValue");
const symbolValue = document.getElementById("symbolValue");
const originalPriceValue = document.getElementById("originalPriceValue");
const usdPriceValue = document.getElementById("usdPriceValue");
const rateValue = document.getElementById("rateValue");
const inrPriceValue = document.getElementById("inrPriceValue");
const unitValue = document.getElementById("unitValue");
const updatedValue = document.getElementById("updatedValue");
const noteMessage = document.getElementById("noteMessage");
const chartCaption = document.getElementById("chartCaption");
const chartWarning = document.getElementById("chartWarning");
const errorMessage = document.getElementById("errorMessage");
const usdChangeValue = document.getElementById("usdChangeValue");
const inrChangeValue = document.getElementById("inrChangeValue");
const trendStatusValue = document.getElementById("trendStatusValue");
const insightList = document.getElementById("insightList");
const usdChartCanvas = document.getElementById("usdChart");
const inrChartCanvas = document.getElementById("inrChart");

let usdChart = null;
let inrChart = null;

const commodityInsights = {
    Gold: [
        "Gold is commonly used as an inflation hedge and portfolio diversifier.",
        "INR movement affects Indian gold prices.",
        "This is not city-wise jewellery gold rate.",
    ],
    Silver: [
        "Silver has both precious metal and industrial demand.",
        "Silver can be more volatile than gold.",
    ],
    "Crude Oil": [
        "Crude oil prices can affect inflation, fuel prices, and India's import bill.",
        "India imports a large portion of crude oil, so global crude prices matter.",
    ],
    "Natural Gas": [
        "Natural gas can affect energy, fertilizer, and industrial sectors.",
    ],
    Copper: [
        "Copper is linked with infrastructure, manufacturing, and industrial demand.",
    ],
    Wheat: [
        "Agricultural commodity prices can be affected by weather, supply, demand, and global trade.",
    ],
    Corn: [
        "Agricultural commodity prices can be affected by weather, supply, demand, and global trade.",
    ],
    Coffee: [
        "Agricultural commodity prices can be affected by weather, supply, demand, and global trade.",
    ],
};

function formatUsd(value) {
    return new Intl.NumberFormat("en-US", {
        style: "currency",
        currency: "USD",
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
    }).format(value);
}

function formatInr(value) {
    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
    }).format(value);
}

function formatNumber(value) {
    return new Intl.NumberFormat("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 4,
    }).format(value);
}

function formatPercent(value) {
    const sign = value > 0 ? "+" : "";
    return `${sign}${value.toFixed(2)}%`;
}

function showLoading() {
    checkPriceButton.disabled = true;
    checkPriceButton.textContent = "Checking...";
    errorMessage.textContent = "";
    chartWarning.textContent = "";
    noteMessage.textContent = "Loading latest futures price, USD-INR rate, charts, and insights...";
    chartCaption.textContent = "Waiting for latest data.";
}

function stopLoading() {
    checkPriceButton.disabled = false;
    checkPriceButton.textContent = "Check Price";
}

function showError(message) {
    errorMessage.textContent = message;
    noteMessage.textContent = "Please try again in a moment.";
    resetTrendCards();
}

function showLatestData(data) {
    commodityValue.textContent = data.commodity_name;
    symbolValue.textContent = data.yahoo_symbol;
    originalPriceValue.textContent = `${formatNumber(data.latest_price_original)} ${data.original_unit}`;
    usdPriceValue.textContent = formatUsd(data.price_usd);
    rateValue.textContent = formatInr(data.usd_inr_rate);
    inrPriceValue.textContent = formatInr(data.price_inr);
    unitValue.textContent = data.converted_unit;
    updatedValue.textContent = `Last updated: ${data.last_updated}`;
    noteMessage.textContent = data.note;
}

function destroyOldCharts() {
    if (usdChart) {
        usdChart.destroy();
        usdChart = null;
    }

    if (inrChart) {
        inrChart.destroy();
        inrChart = null;
    }
}

function createLineChart(canvas, labels, prices, label, color, formatter) {
    return new Chart(canvas, {
        type: "line",
        data: {
            labels: labels,
            datasets: [
                {
                    label: label,
                    data: prices,
                    borderColor: color,
                    backgroundColor: color === "#18a058" ? "rgba(24, 160, 88, 0.12)" : "rgba(11, 107, 203, 0.12)",
                    borderWidth: 3,
                    fill: true,
                    pointRadius: 2,
                    pointHoverRadius: 5,
                    tension: 0.3,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false,
                },
                tooltip: {
                    callbacks: {
                        label: (context) => formatter(context.raw),
                    },
                },
            },
            scales: {
                x: {
                    title: {
                        display: true,
                        text: "Date",
                    },
                    ticks: {
                        maxRotation: 0,
                        autoSkip: true,
                        maxTicksLimit: 8,
                    },
                    grid: {
                        display: false,
                    },
                },
                y: {
                    title: {
                        display: true,
                        text: "Price",
                    },
                    ticks: {
                        callback: (value) => formatter(value),
                    },
                    grid: {
                        color: "rgba(102, 117, 138, 0.18)",
                    },
                },
            },
        },
    });
}

function calculateChangePercent(prices) {
    if (prices.length < 2 || prices[0] === 0) {
        return 0;
    }

    const firstPrice = prices[0];
    const lastPrice = prices[prices.length - 1];
    return ((lastPrice - firstPrice) / firstPrice) * 100;
}

function getTrendStatus(changePercent) {
    if (changePercent > 1) {
        return "Rising trend";
    }

    if (changePercent < -1) {
        return "Falling trend";
    }

    return "Flat trend";
}

function showInsightPoints(commodityName) {
    const points = commodityInsights[commodityName] || [];
    insightList.innerHTML = "";

    points.forEach((point) => {
        const item = document.createElement("li");
        item.textContent = point;
        insightList.appendChild(item);
    });
}

function resetTrendCards() {
    usdChangeValue.textContent = "--";
    inrChangeValue.textContent = "--";
    trendStatusValue.textContent = "--";
}

function showChartsAndInsights(data) {
    destroyOldCharts();

    if (!data.labels.length || !data.prices_usd.length || !data.prices_inr.length) {
        chartWarning.textContent = "Historical data is unavailable for the selected commodity and period.";
        chartCaption.textContent = "No chart data available.";
        resetTrendCards();
        showInsightPoints(data.commodity_name);
        return;
    }

    usdChart = createLineChart(
        usdChartCanvas,
        data.labels,
        data.prices_usd,
        "Commodity Price Trend in USD",
        "#0b6bcb",
        formatUsd
    );

    inrChart = createLineChart(
        inrChartCanvas,
        data.labels,
        data.prices_inr,
        "Commodity Price Trend in INR",
        "#18a058",
        formatInr
    );

    const usdChange = calculateChangePercent(data.prices_usd);
    const inrChange = calculateChangePercent(data.prices_inr);
    const trendStatus = getTrendStatus(usdChange);

    usdChangeValue.textContent = formatPercent(usdChange);
    inrChangeValue.textContent = formatPercent(inrChange);
    trendStatusValue.textContent = trendStatus;
    showInsightPoints(data.commodity_name);

    chartCaption.textContent = `${data.commodity_name} ${data.period} trend. USD-INR rate used: ${formatInr(data.usd_inr_rate_used)}.`;
}

async function fetchLatestData(commodity) {
    const url = `/api/latest?commodity=${encodeURIComponent(commodity)}`;
    const response = await fetch(url);
    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.message || data.error || "Could not load commodity data.");
    }

    return data;
}

async function fetchHistoryData(commodity, period) {
    const url = `/api/history?commodity=${encodeURIComponent(commodity)}&period=${encodeURIComponent(period)}`;
    const response = await fetch(url);
    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.message || data.error || "Historical data is unavailable.");
    }

    return data;
}

async function checkPrice() {
    const commodity = commoditySelect.value;
    const period = periodSelect.value;

    showLoading();

    try {
        const latestData = await fetchLatestData(commodity);
        showLatestData(latestData);

        try {
            const historyData = await fetchHistoryData(commodity, period);
            showChartsAndInsights(historyData);
        } catch (chartError) {
            destroyOldCharts();
            chartWarning.textContent = chartError.message;
            chartCaption.textContent = "Historical data is unavailable.";
            resetTrendCards();
            showInsightPoints(latestData.commodity_name);
        }
    } catch (error) {
        destroyOldCharts();
        showError(error.message);
    } finally {
        stopLoading();
    }
}

checkPriceButton.addEventListener("click", checkPrice);
document.addEventListener("DOMContentLoaded", checkPrice);
