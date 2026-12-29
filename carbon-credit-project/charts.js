(() => {
  "use strict";

  console.log("CarbonIQ charts and live analytics starting...");

  const $ = (id) => document.getElementById(id);
  const chartInstances = {};

  const number = (value) =>
    Number(value || 0).toLocaleString("en-US", {
      maximumFractionDigits: 2
    });

  const money = (value) =>
    "$" + Number(value || 0).toLocaleString("en-US", {
      maximumFractionDigits: 2
    });

  async function getJSON(url) {
    const response = await fetch(url, {
      headers: { Accept: "application/json" },
      cache: "no-store",
      credentials: "same-origin"
    });

    if (!response.ok) {
      throw new Error(`${url} returned HTTP ${response.status}`);
    }

    return response.json();
  }

  function drawChart(id, config) {
    const canvas = $(id);
    if (!canvas) {
      console.error(`Missing chart canvas: ${id}`);
      return;
    }

    if (typeof Chart === "undefined") {
      console.error(
        "Chart.js did not load. Check your internet connection and the Chart.js CDN in base.html."
      );
      return;
    }

    if (chartInstances[id]) {
      chartInstances[id].destroy();
    }

    chartInstances[id] = new Chart(canvas, config);
  }

  const commonOptions = {
    responsive: true,
    maintainAspectRatio: false,
    interaction: {
      intersect: false,
      mode: "index"
    },
    plugins: {
      legend: {
        labels: {
          color: "#b8cec1",
          usePointStyle: true,
          padding: 18
        }
      },
      tooltip: {
        backgroundColor: "#10251b",
        titleColor: "#ffffff",
        bodyColor: "#dcece2",
        borderColor: "#28533b",
        borderWidth: 1
      }
    },
    scales: {
      x: {
        ticks: { color: "#91ab9b" },
        grid: { color: "rgba(145,171,155,0.10)" }
      },
      y: {
        beginAtZero: true,
        ticks: { color: "#91ab9b" },
        grid: { color: "rgba(145,171,155,0.12)" }
      }
    }
  };

  async function loadTrendCharts() {
    const [dailyResult, blockchainResult] = await Promise.allSettled([
      getJSON("/api/chart/daily"),
      getJSON("/api/chart/blockchain")
    ]);

    if (dailyResult.status === "fulfilled") {
      const daily = dailyResult.value;
      const labels = daily.map(row => String(row.day).slice(0, 10));

      drawChart("creditsTrend", {
        type: "line",
        data: {
          labels,
          datasets: [{
            label: "Carbon credits",
            data: daily.map(row => Number(row.credits || 0)),
            borderColor: "#32df91",
            backgroundColor: "rgba(50,223,145,0.12)",
            fill: true,
            tension: 0.35,
            pointRadius: 3
          }]
        },
        options: commonOptions
      });

      drawChart("volumeChart", {
        type: "bar",
        data: {
          labels,
          datasets: [{
            label: "Transaction value (USD)",
            data: daily.map(row => Number(row.volume || 0)),
            backgroundColor: "#58a6ff",
            borderRadius: 5
          }]
        },
        options: {
          ...commonOptions,
          scales: {
            ...commonOptions.scales,
            y: {
              ...commonOptions.scales.y,
              ticks: {
                color: "#91ab9b",
                callback: value => "$" + Number(value).toLocaleString()
              }
            }
          }
        }
      });

      drawChart("co2Chart", {
        type: "line",
        data: {
          labels,
          datasets: [{
            label: "CO₂e tonnes",
            data: daily.map(row => Number(row.co2 || 0)),
            borderColor: "#bd91ff",
            backgroundColor: "rgba(189,145,255,0.13)",
            fill: true,
            tension: 0.35,
            pointRadius: 3
          }]
        },
        options: commonOptions
      });
    } else {
      console.error("Daily analytics failed:", dailyResult.reason);
    }

    if (blockchainResult.status === "fulfilled") {
      const rows = blockchainResult.value;

      drawChart("blockchainChart", {
        type: "doughnut",
        data: {
          labels: rows.map(row => row.blockchain || "Unknown"),
          datasets: [{
            label: "Transactions",
            data: rows.map(row => Number(row.transactions || 0)),
            backgroundColor: [
              "#32df91", "#58a6ff", "#bd91ff",
              "#ffb454", "#ff718d", "#53d8d1",
              "#b8cf73", "#8b9aaa"
            ],
            borderColor: "#0a1911",
            borderWidth: 3,
            hoverOffset: 8
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: {
              position: "bottom",
              labels: {
                color: "#b8cec1",
                padding: 16,
                usePointStyle: true
              }
            }
          }
        }
      });
    } else {
      console.error("Blockchain analytics failed:", blockchainResult.reason);
    }
  }

  async function refreshKPIs() {
    try {
      const stats = await getJSON("/api/dashboard");

      if ($("transactionsKpi")) {
        $("transactionsKpi").textContent = number(stats.transactions);
      }
      if ($("creditsKpi")) {
        $("creditsKpi").textContent = number(stats.credits);
      }

      // Update the remaining two KPI cards without changing their HTML.
      const strongElements = document.querySelectorAll(".kpi strong");
      if (strongElements[2]) {
        strongElements[2].textContent = money(stats.volume);
      }
      if (strongElements[3]) {
        strongElements[3].textContent = number(stats.co2);
      }
    } catch (error) {
      console.error("KPI refresh failed:", error);
    }
  }

  function addTextElement(parent, tag, text, className) {
    const element = document.createElement(tag);
    element.textContent = text == null ? "" : String(text);
    if (className) element.className = className;
    parent.appendChild(element);
    return element;
  }

  async function refreshLiveFeed() {
    try {
      const rows = await getJSON("/api/live");
      const feed = $("liveFeed");
      if (!feed) return;

      const fragment = document.createDocumentFragment();

      rows.forEach(row => {
        const item = document.createElement("div");
        item.className = "live-item";

        addTextElement(item, "div", "↗", "transaction-icon");

        const details = document.createElement("div");
        addTextElement(details, "strong", row.transaction_id || "Unknown transaction");
        addTextElement(
          details,
          "small",
          `${row.project_name || "Carbon project"} · ${row.blockchain || "Unknown"}`
        );
        item.appendChild(details);

        const credits = document.createElement("div");
        credits.className = "live-credits";
        addTextElement(credits, "strong", number(row.credits));
        addTextElement(credits, "small", "credits");
        item.appendChild(credits);

        addTextElement(
          item,
          "span",
          row.status || "Unknown",
          "status " + String(row.status || "unknown").toLowerCase()
        );

        fragment.appendChild(item);
      });

      feed.replaceChildren(fragment);

      if (rows.length === 0) {
        addTextElement(feed, "p", "No transactions available yet.");
      }
    } catch (error) {
      console.error("Live transaction feed refresh failed:", error);
    }
  }

  async function refreshAll() {
    await Promise.all([
      refreshKPIs(),
      refreshLiveFeed()
    ]);
  }

  function start() {
    if (typeof Chart === "undefined") {
      console.error("Chart.js is unavailable; charts cannot be drawn.");
    } else {
      loadTrendCharts().catch(error =>
        console.error("Chart initialization failed:", error)
      );
    }

    refreshAll();

    // Refresh live database metrics and the transaction feed every 10 seconds.
    window.setInterval(refreshAll, 10000);

    // Refresh chart datasets every 30 seconds.
    window.setInterval(() => {
      loadTrendCharts().catch(error =>
        console.error("Chart refresh failed:", error)
      );
    }, 30000);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
