/**
 * PharmaGuard Frontend Application
 * Handles Telemetry Rendering, Chart.js Visualization,
 * Verification Flows, and Tamper Simulation
 */

let telemetryChart = null;

document.addEventListener("DOMContentLoaded", () => {
  initChart();
  loadRecords();
});

// Initialize Chart.js Telemetry Graph
function initChart() {
  const ctx = document.getElementById("telemetryChart").getContext("2d");
  telemetryChart = new Chart(ctx, {
    type: "line",
    data: {
      labels: [],
      datasets: [
        {
          label: "Temperature (°C)",
          data: [],
          borderColor: "#0284c7",
          backgroundColor: "rgba(2, 132, 199, 0.1)",
          borderWidth: 2,
          pointRadius: 4,
          pointBackgroundColor: [],
          tension: 0.3,
          yAxisID: "y"
        },
        {
          label: "Humidity (%)",
          data: [],
          borderColor: "#0d9488",
          borderDash: [4, 4],
          borderWidth: 1.5,
          pointRadius: 2,
          pointBackgroundColor: "#0d9488",
          tension: 0.3,
          yAxisID: "y1"
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: {
        mode: "index",
        intersect: false
      },
      scales: {
        y: {
          type: "linear",
          display: true,
          position: "left",
          title: {
            display: true,
            text: "Temperature (°C)"
          },
          suggestedMin: 0,
          suggestedMax: 12
        },
        y1: {
          type: "linear",
          display: true,
          position: "right",
          title: {
            display: true,
            text: "Humidity (%)"
          },
          grid: {
            drawOnChartArea: false
          },
          suggestedMin: 20,
          suggestedMax: 80
        }
      }
    }
  });
}

// Load Telemetry Records and Update Dashboard
async function loadRecords() {
  const batchId = document.getElementById("batch-select").value;
  try {
    const res = await fetch(`/api/records?batch_id=${encodeURIComponent(batchId)}`);
    const data = await res.json();
    renderTable(data.records);
    updateChart(data.records);
    loadStats(batchId);
  } catch (err) {
    console.error("Failed to load records:", err);
  }
}

// Fetch and Update KPI Cards
async function loadStats(batchId) {
  try {
    const res = await fetch(`/api/statistics?batch_id=${encodeURIComponent(batchId)}`);
    const data = await res.json();
    const stats = data.db_stats;
    document.getElementById("metric-total").innerText = stats.total_records;
    document.getElementById("metric-normal").innerText = stats.normal_count;
    document.getElementById("metric-excursions").innerText = stats.excursion_count;
    document.getElementById("metric-anchored").innerText = stats.anchored_count;
    document.getElementById("metric-avg-temp").innerText = `${stats.avg_temperature} °C`;
  } catch (err) {
    console.error("Failed to update stats:", err);
  }
}

// Render Audit Trail Table
function renderTable(records) {
  const tbody = document.getElementById("audit-table-body");
  if (!records || records.length === 0) {
    tbody.innerHTML = `<tr><td colspan="9" class="text-center py-4 text-muted">No telemetry records anchored for this batch yet. Click "Generate Reading" to begin.</td></tr>`;
    return;
  }

  tbody.innerHTML = records.map(r => {
    const isExcursion = r.status === "EXCURSION";
    const statusBadge = isExcursion
      ? `<span class="badge badge-excursion"><i class="fa-solid fa-triangle-exclamation"></i> EXCURSION</span>`
      : `<span class="badge badge-normal"><i class="fa-solid fa-check"></i> NORMAL</span>`;

    const shortDigest = r.digest ? `${r.digest.substring(0, 10)}...${r.digest.substring(r.digest.length - 8)}` : "Pending";
    const shortTx = r.tx_hash ? `${r.tx_hash.substring(0, 10)}...` : "Pending";

    return `
      <tr>
        <td><strong>#${r.sequence_number}</strong></td>
        <td><code>${r.record_id}</code></td>
        <td><small>${r.captured_at_utc.replace("T", " ").replace("Z", "")}</small></td>
        <td><strong style="color: ${isExcursion ? '#dc2626' : '#0284c7'}">${r.temperature_c.toFixed(2)} °C</strong></td>
        <td>${r.humidity_percent.toFixed(1)}%</td>
        <td>${statusBadge}</td>
        <td><span class="mono-hash" title="${r.digest}">${shortDigest}</span></td>
        <td>
          <small class="mono-hash" title="Tx: ${r.tx_hash || 'N/A'}">${shortTx}</small>
          <span class="badge badge-normal" style="font-size: 0.65rem">Block #${r.block_number || 'N/A'}</span>
        </td>
        <td>
          <div class="action-btns">
            <button class="btn btn-sm btn-primary" onclick="verifyRecord('${r.record_id}')" title="Verify On-Chain Integrity">
              <i class="fa-solid fa-fingerprint"></i> Verify
            </button>
            <button class="btn btn-sm btn-outline" onclick="openTamperModal('${r.record_id}', ${r.temperature_c}, ${r.humidity_percent})" title="Simulate Database Alteration">
              <i class="fa-solid fa-user-secret"></i> Tamper
            </button>
          </div>
        </td>
      </tr>
    `;
  }).join("");
}

// Update Trend Chart
function updateChart(records) {
  if (!telemetryChart) return;
  // Chart needs records in chronological order
  const chronological = [...records].reverse().slice(-20);
  
  telemetryChart.data.labels = chronological.map(r => `#${r.sequence_number}`);
  telemetryChart.data.datasets[0].data = chronological.map(r => r.temperature_c);
  telemetryChart.data.datasets[0].pointBackgroundColor = chronological.map(r => 
    r.status === "EXCURSION" ? "#dc2626" : "#0284c7"
  );
  telemetryChart.data.datasets[1].data = chronological.map(r => r.humidity_percent);
  telemetryChart.update();
}

// Generate New Telemetry
async function generateReading(forceExcursion = false, excursionType = "HIGH_TEMP") {
  const batchId = document.getElementById("batch-select").value;
  try {
    const res = await fetch("/api/telemetry/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        batch_id: batchId,
        count: 1,
        force_excursion: forceExcursion,
        excursion_type: excursionType
      })
    });
    const data = await res.json();
    if (data.success) {
      loadRecords();
    }
  } catch (err) {
    console.error("Failed to generate reading:", err);
  }
}

// Generate Multiple Readings
async function generateBatch(count = 5) {
  const batchId = document.getElementById("batch-select").value;
  try {
    const res = await fetch("/api/telemetry/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        batch_id: batchId,
        count: count,
        force_excursion: false
      })
    });
    const data = await res.json();
    if (data.success) {
      loadRecords();
    }
  } catch (err) {
    console.error("Failed to generate batch:", err);
  }
}

// Verify Record Integrity On-Chain
async function verifyRecord(recordId) {
  openModal("verifyModal");
  const modalBody = document.getElementById("verify-modal-body");
  modalBody.innerHTML = `
    <div class="spinner-center">
      <i class="fa-solid fa-spinner fa-spin fa-2x"></i>
      <p>Recomputing canonical hash and querying smart contract...</p>
    </div>
  `;

  try {
    const res = await fetch("/api/telemetry/verify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ record_id: recordId })
    });
    const data = await res.json();

    const isMatch = data.is_match;
    const bannerClass = isMatch ? "match" : "mismatch";
    const bannerIcon = isMatch ? "fa-circle-check" : "fa-triangle-exclamation";
    const bannerTitle = isMatch ? "Cryptographic Match (Authentic)" : "TAMPER DETECTED: Hash Mismatch!";
    
    modalBody.innerHTML = `
      <div class="verify-result-banner ${bannerClass}">
        <i class="fa-solid ${bannerIcon} verify-banner-icon"></i>
        <div class="verify-banner-text">
          <h4>${bannerTitle}</h4>
          <p>${data.message}</p>
        </div>
      </div>

      <div class="verify-grid">
        <div class="verify-card">
          <h5><i class="fa-solid fa-database"></i> Local Database Record (Current)</h5>
          <div class="code-box">
Temperature: ${data.stored_record.temperature_c} °C
Humidity:    ${data.stored_record.humidity_percent} %
Timestamp:   ${data.stored_record.captured_at_utc}
Status:      ${data.stored_record.status}
          </div>
        </div>

        <div class="verify-card">
          <h5><i class="fa-solid fa-code"></i> Canonical Representation (Normalized for Hashing)</h5>
          <div class="code-box">${data.canonical_payload_json}</div>
        </div>

        <div class="verify-card">
          <h5><i class="fa-solid fa-calculator"></i> Recomputed SHA-256 Digest</h5>
          <div class="code-box" style="color: ${isMatch ? '#4ade80' : '#f87171'}">${data.recomputed_digest}</div>
        </div>

        <div class="verify-card">
          <h5><i class="fa-solid fa-link"></i> Smart Contract On-Chain Anchor</h5>
          <div class="code-box" style="color: #38bdf8">${data.on_chain_digest || 'No on-chain record found'}</div>
          <small class="text-muted mt-2 d-block" style="font-size: 0.72rem">
            Anchored in Block #${data.on_chain_block || 'N/A'} | Tx: ${data.on_chain_tx_hash || 'N/A'}
          </small>
        </div>
      </div>
    `;
  } catch (err) {
    modalBody.innerHTML = `<div class="verify-result-banner mismatch">Verification request failed: ${err}</div>`;
  }
}

// Tamper Simulation Modal
function openTamperModal(recordId, currentTemp, currentHumidity) {
  document.getElementById("tamper-record-id").value = recordId;
  document.getElementById("tamper-display-id").value = recordId;
  document.getElementById("tamper-temp").value = (currentTemp + 15.0).toFixed(2);
  document.getElementById("tamper-humidity").value = currentHumidity.toFixed(2);
  openModal("tamperModal");
}

async function executeTamper(e) {
  e.preventDefault();
  const recordId = document.getElementById("tamper-record-id").value;
  const newTemp = document.getElementById("tamper-temp").value;
  const newHumidity = document.getElementById("tamper-humidity").value;

  try {
    const res = await fetch("/api/telemetry/tamper", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        record_id: recordId,
        temperature_c: parseFloat(newTemp),
        humidity_percent: parseFloat(newHumidity)
      })
    });
    const data = await res.json();
    if (data.success) {
      closeModal("tamperModal");
      await loadRecords();
      // Immediately open verify modal to highlight tamper detection
      verifyRecord(recordId);
    }
  } catch (err) {
    alert("Tamper simulation failed: " + err);
  }
}

// Batch Creation Modal
function openNewBatchModal() {
  openModal("batchModal");
}

async function createBatch(e) {
  e.preventDefault();
  const batchId = document.getElementById("new-batch-id").value;
  const productName = document.getElementById("new-batch-product").value;
  const tempMin = document.getElementById("new-batch-min").value;
  const tempMax = document.getElementById("new-batch-max").value;

  try {
    const res = await fetch("/api/batches", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        batch_id: batchId,
        product_name: productName,
        temp_min: parseFloat(tempMin),
        temp_max: parseFloat(tempMax)
      })
    });
    const data = await res.json();
    if (data.success) {
      closeModal("batchModal");
      // Add to select dropdown and select it
      const select = document.getElementById("batch-select");
      const opt = document.createElement("option");
      opt.value = batchId;
      opt.innerText = `${batchId} (${productName})`;
      select.appendChild(opt);
      select.value = batchId;
      loadRecords();
    }
  } catch (err) {
    alert("Failed to create batch: " + err);
  }
}

// Modal Helpers
function openModal(modalId) {
  document.getElementById(modalId).classList.add("active");
}

function closeModal(modalId) {
  document.getElementById(modalId).classList.remove("active");
}

