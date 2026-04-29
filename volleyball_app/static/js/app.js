const state = {
  matchId: null,
  matchStatus: "in_progress",
  currentSet: 0,
  selectedPlayerId: null,
  players: [],
  liveStats: {},
  dashboardMode: "live",
  selectedSet: 1,
  actionHistory: [],
  removeConfirmPlayerId: null,
};

const STAT_ORDER = [
  "kills",
  "attack_errors",
  "attacks",
  "assists",
  "digs",
  "solo_blocks",
  "assist_blocks",
  "block_errors",
  "aces",
  "serve_errors",
  "serve_attempts",
  "pass_3",
  "pass_2",
  "pass_1",
  "pass_0",
];

function showToast(message, type = "error") {
  const toast = document.getElementById("error-toast");
  toast.classList.remove("success", "warning", "error");
  toast.classList.add(type);
  toast.textContent = message;
  toast.classList.add("show");
  window.setTimeout(() => toast.classList.remove("show"), 3000);
}

async function api(url, method = "GET", body = null) {
  const options = { method, headers: {} };
  if (body !== null) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch(url, options);
  const payload = await response.json();
  if (!response.ok) {
    const error = new Error(payload.error || "Request failed.");
    error.code = payload.code;
    throw error;
  }
  return payload;
}

function selectedPlayer() {
  return state.players.find((player) => player.player_id === state.selectedPlayerId);
}

function statValue(playerId, key) {
  const line = state.liveStats[playerId]?.stats || {};
  return Number(line[key] || 0);
}

function totalAttackAttempts(line) {
  return Number(line.kills || 0) + Number(line.attack_errors || 0) + Number(line.attacks || 0);
}

function totalServeAttempts(line) {
  return Number(line.aces || 0) + Number(line.serve_errors || 0) + Number(line.serve_attempts || 0);
}

function totalBlockAttempts(line) {
  return Number(line.solo_blocks || 0) + Number(line.assist_blocks || 0) + Number(line.block_errors || 0);
}

function blockEfficiencyPercent(line) {
  const total = totalBlockAttempts(line);
  if (total === 0) {
    return null;
  }
  const blockKills = Number(line.solo_blocks || 0) + (Number(line.assist_blocks || 0) * 0.5);
  return ((blockKills - Number(line.block_errors || 0)) / total) * 100;
}

function formatDecimal(value) {
  if (value === null || value === undefined) {
    return "—";
  }
  return Number(value).toFixed(3);
}

async function loadPlayers() {
  state.players = await api("/api/players");
  if (!state.selectedPlayerId && state.players.length > 0) {
    state.selectedPlayerId = state.players[0].player_id;
  }
  renderRoster();
}

function renderRoster() {
  const list = document.getElementById("roster-list");
  list.innerHTML = "";
  state.players.forEach((player) => {
    const row = document.createElement("div");
    row.className = "roster-row";
    const button = document.createElement("button");
    button.type = "button";
    button.className = "roster-item";
    if (player.player_id === state.selectedPlayerId) {
      button.classList.add("selected");
    }
    const kills = statValue(player.player_id, "kills");
    const errors = statValue(player.player_id, "attack_errors");
    const line = state.liveStats[player.player_id]?.stats || {};
    const attempts = totalAttackAttempts(line);
    button.innerHTML = `
      <div class="roster-main">
        <span class="badge">#${player.number}</span>
        <span>${player.name}</span>
      </div>
      <div class="mini">K ${kills} | E ${errors} | ATT ${attempts}</div>
    `;
    button.addEventListener("click", () => {
      state.selectedPlayerId = player.player_id;
      renderRoster();
      renderSelectedPlayerHeader();
      renderStatButtonTallies();
    });
    row.appendChild(button);

    const removeButton = document.createElement("button");
    removeButton.type = "button";
    removeButton.className = "roster-remove-btn";
    removeButton.textContent = "✕";
    removeButton.setAttribute("aria-label", `Remove ${player.name}`);
    removeButton.addEventListener("click", (event) => {
      event.stopPropagation();
      state.removeConfirmPlayerId = player.player_id;
      renderRoster();
    });
    row.appendChild(removeButton);

    if (state.removeConfirmPlayerId === player.player_id) {
      const confirm = document.createElement("div");
      confirm.className = "roster-remove-confirm";
      confirm.innerHTML = `
        <div class="mini">Remove ${player.name}? All stats will be deleted.</div>
        <div class="roster-remove-actions">
          <button type="button" class="outline-btn roster-inline-btn">Cancel</button>
          <button type="button" class="danger-outline-btn roster-inline-btn">Confirm Remove</button>
        </div>
      `;
      const cancel = confirm.querySelector(".outline-btn");
      const submit = confirm.querySelector(".danger-outline-btn");
      cancel.addEventListener("click", () => {
        state.removeConfirmPlayerId = null;
        renderRoster();
      });
      submit.addEventListener("click", () => {
        removePlayerFromMatch(player).catch(() => {
          showToast("Could not remove player — please try again", "error");
          state.removeConfirmPlayerId = null;
          renderRoster();
        });
      });
      row.appendChild(confirm);
    }
    list.appendChild(row);
  });
}

async function removePlayerFromMatch(player) {
  const matchIdForDelete = state.matchId || "roster";
  await api(`/api/match/${matchIdForDelete}/player/${player.player_id}`, "DELETE");
  state.players = state.players.filter((item) => item.player_id !== player.player_id);
  delete state.liveStats[player.player_id];
  state.removeConfirmPlayerId = null;
  if (state.selectedPlayerId === player.player_id) {
    state.selectedPlayerId = null;
  }
  renderRoster();
  renderSelectedPlayerHeader();
  renderStatButtonTallies();
  renderMiniScoreboard();
  renderLastAction();
  renderActionLog();
  showToast(`Removed: ${player.name}`, "error");
}

function renderSelectedPlayerHeader() {
  const player = selectedPlayer();
  document.getElementById("selected-player").textContent = player
    ? `${player.name} #${player.number}`
    : "Select a player";
  document.getElementById("set-badge").textContent =
    state.currentSet > 0 ? `SET ${state.currentSet}` : "SET -";
}

function setButtonValue(statName, value) {
  const element = document.querySelector(`[data-value-for="${statName}"]`);
  if (element) {
    element.textContent = String(value);
  }
}

function renderStatButtonTallies() {
  const player = selectedPlayer();
  const playerId = player ? player.player_id : "";
  const line = state.liveStats[playerId]?.stats || {};
  STAT_ORDER.forEach((name) => setButtonValue(name, statValue(playerId, name)));
  const totalAttacks = totalAttackAttempts(line);
  const totalServes = totalServeAttempts(line);
  const totalBlocks = totalBlockAttempts(line);
  const offenseEff = totalAttacks > 0
    ? (Number(line.kills || 0) - Number(line.attack_errors || 0)) / totalAttacks
    : null;
  const acePct = totalServes > 0 ? Number(line.aces || 0) / totalServes : null;
  const blockEff = blockEfficiencyPercent(line);
  const blockEffElement = document.getElementById("defense-efficiency");
  document.getElementById("offense-total-attempts").textContent = `Total Attempts: ${totalAttacks}`;
  document.getElementById("offense-efficiency").textContent = `Efficiency: ${formatDecimal(offenseEff)}`;
  document.getElementById("defense-total-attempts").textContent = `Total Block Attempts: ${totalBlocks}`;
  blockEffElement.textContent = `Block Efficiency: ${blockEff === null ? "—" : `${blockEff.toFixed(1)}%`}`;
  blockEffElement.classList.remove("negative", "positive", "neutral");
  if (blockEff === null || blockEff === 0) {
    blockEffElement.classList.add("neutral");
  } else if (blockEff < 0) {
    blockEffElement.classList.add("negative");
  } else {
    blockEffElement.classList.add("positive");
  }
  document.getElementById("serving-total-attempts").textContent = `Total Serve Attempts: ${totalServes}`;
  document.getElementById("serving-ace-pct").textContent = `Ace %: ${formatDecimal(acePct)}`;
}

function flashButton(button) {
  button.classList.add("flash");
  window.setTimeout(() => button.classList.remove("flash"), 160);
}

async function startMatch() {
  if (state.players.length === 0) {
    showToast("Add at least one player before starting a match.", "warning");
    return;
  }
  const payload = await api("/api/match/start", "POST", {});
  state.matchId = payload.match_id;
  state.matchStatus = "in_progress";
  state.currentSet = 0;
  state.liveStats = {};
  state.actionHistory = [];
  renderSelectedPlayerHeader();
  renderLastAction();
  renderActionLog();
  updateUndoButtonState();
}

async function endMatch() {
  if (!state.matchId) {
    showToast("Start a match first.", "warning");
    return;
  }
  const payload = await api(`/api/match/${state.matchId}/end`, "POST", {});
  state.matchStatus = payload.status;
  showToast("Match finished.", "success");
  await loadMatchResults();
}

async function nextSet() {
  if (!state.matchId) {
    showToast("Start a match first.");
    return;
  }
  const payload = await api(
    `/api/match/${state.matchId}/set/start`,
    "POST",
    {}
  );
  state.currentSet = Number(payload.set_number);
  await refreshLiveStats();
  await refreshHistory();
  await loadDashboardData();
}

async function refreshLiveStats() {
  if (!state.matchId || state.currentSet < 1) {
    state.liveStats = {};
    renderRoster();
    renderSelectedPlayerHeader();
    renderStatButtonTallies();
    renderMiniScoreboard();
    return;
  }
  state.liveStats = await api(`/api/match/${state.matchId}/live`);
  renderRoster();
  renderSelectedPlayerHeader();
  renderStatButtonTallies();
  renderMiniScoreboard();
}

function formatTime(isoValue) {
  const date = new Date(isoValue);
  return date.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
}

async function refreshHistory() {
  if (!state.matchId) {
    state.actionHistory = [];
    renderLastAction();
    renderActionLog();
    updateUndoButtonState();
    return;
  }
  state.actionHistory = await api(`/api/match/${state.matchId}/history`);
  renderLastAction();
  renderActionLog();
  updateUndoButtonState();
}

function renderLastAction() {
  const label = document.getElementById("last-action-label");
  const top = state.actionHistory[0];
  if (!top) {
    label.textContent = "Last: No actions yet";
    return;
  }
  const player = state.players.find((row) => row.name === top.player_name);
  const jersey = player ? `#${player.number} ` : "";
  label.textContent = `Last: ${top.stat_label} — ${jersey}${top.player_name} (Set ${top.set_number})`;
}

function renderActionLog() {
  const list = document.getElementById("action-log-list");
  list.innerHTML = "";
  if (state.actionHistory.length === 0) {
    list.innerHTML = '<div class="dim">No actions recorded yet.</div>';
    return;
  }
  state.actionHistory.forEach((entry) => {
    const player = state.players.find((row) => row.name === entry.player_name);
    const jersey = player ? `#${player.number} ` : "";
    const row = document.createElement("div");
    row.className = "action-log-row";
    row.innerHTML = `
      <span class="action-time">${formatTime(entry.timestamp)}</span>
      <span class="action-text">${entry.stat_label} — ${jersey}${entry.player_name} (Set ${entry.set_number})</span>
    `;
    list.appendChild(row);
  });
}

function updateUndoButtonState() {
  const button = document.getElementById("undo-btn");
  button.disabled = state.actionHistory.length === 0;
}

function renderMiniScoreboard() {
  const body = document.getElementById("mini-scoreboard-body");
  body.innerHTML = "";
  state.players.forEach((player) => {
    const kills = statValue(player.player_id, "kills");
    const errors = statValue(player.player_id, "attack_errors");
    const line = state.liveStats[player.player_id]?.stats || {};
    const attempts = totalAttackAttempts(line);
    const efficiency =
      attempts > 0 ? ((kills - errors) / attempts).toFixed(3) : "—";
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${player.name}</td>
      <td class="table-number">${kills}</td>
      <td class="table-number">${errors}</td>
      <td class="table-number">${attempts}</td>
      <td class="table-number">${efficiency}</td>
    `;
    body.appendChild(tr);
  });
}

async function addPlayer(event) {
  event.preventDefault();
  const name = document.getElementById("player-name").value;
  const number = Number(document.getElementById("player-number").value);
  await api("/api/players", "POST", { name, number });
  event.target.reset();
  await loadPlayers();
}

async function recordStat(statName, button) {
  if (!state.matchId || state.currentSet < 1 || !state.selectedPlayerId) {
    showToast("Start match/set and select a player.", "warning");
    return;
  }
  await api(`/api/match/${state.matchId}/stat`, "POST", {
    player_id: state.selectedPlayerId,
    set_number: state.currentSet,
    stat_name: statName,
    value: 1,
  });
  flashButton(button);
  await refreshLiveStats();
  await refreshHistory();
}

async function undoLast() {
  if (!state.matchId) {
    showToast("No active match.", "warning");
    return;
  }
  const button = document.getElementById("undo-btn");
  const previousLabel = button.textContent;
  button.disabled = true;
  button.textContent = "Undoing...";
  try {
    const payload = await api(`/api/match/${state.matchId}/stat/last`, "DELETE");
    const undone = payload.undone;
    const player = state.players.find((row) => row.name === undone.player_name);
    const jersey = player ? `#${player.number} ` : "";
    showToast(
      `Undone: ${undone.action} — ${jersey}${undone.player_name} (Set ${undone.set_number})`,
      "success"
    );
    await refreshLiveStats();
    await refreshHistory();
  } catch (error) {
    if (error.code === "EMPTY_HISTORY") {
      showToast("Nothing left to undo", "warning");
      state.actionHistory = [];
      renderLastAction();
      renderActionLog();
      updateUndoButtonState();
    } else {
      showToast("Undo failed - please try again", "error");
      updateUndoButtonState();
    }
  } finally {
    button.textContent = previousLabel;
  }
}

function statCell(value) {
  if (value === 0 || value === null || value === undefined) {
    return '<span class="dim">—</span>';
  }
  return `<span class="table-number">${value}</span>`;
}

function metricClass(metric, value) {
  if (metric === "hitting_efficiency") {
    if (value > 0) {
      return "positive";
    }
    if (value < 0) {
      return "negative";
    }
    return "neutral";
  }
  if (metric === "passing_average") {
    if (value >= 2.5) {
      return "pass-good";
    }
    if (value >= 2.0) {
      return "pass-mid";
    }
    if (value >= 1.0) {
      return "pass-low";
    }
    return "pass-bad";
  }
  return "";
}

async function loadDashboardData() {
  if (state.dashboardMode === "results") {
    await loadMatchResults();
    return;
  }
  if (!state.matchId) {
    return;
  }
  const summary = await api(`/api/match/${state.matchId}/summary`);
  const totals = await api(`/api/match/${state.matchId}/totals`);
  renderSetPills(summary.set_numbers);
  renderTable(summary, totals);
}

async function loadMatchResults() {
  const rows = await api("/api/match/results");
  const table = document.getElementById("match-results-table");
  let head = "<tr><th>Match ID</th><th>Status</th><th>Sets Played</th></tr>";
  let body = "";
  rows.forEach((row) => {
    body += `<tr><td>${row.match_id}</td><td>${row.status}</td><td class="table-number">${Number(row.current_set || 0)}</td></tr>`;
  });
  if (rows.length === 0) {
    body = "<tr><td colspan='3' class='dim'>No completed matches yet.</td></tr>";
  }
  table.innerHTML = `<thead>${head}</thead><tbody>${body}</tbody>`;
}

function renderSetPills(setNumbers) {
  const wrap = document.getElementById("set-pills");
  wrap.innerHTML = "";
  if (setNumbers.length === 0) {
    return;
  }
  if (!setNumbers.includes(state.selectedSet)) {
    state.selectedSet = setNumbers[0];
  }
  setNumbers.forEach((setNumber) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "pill";
    if (setNumber === state.selectedSet) {
      button.classList.add("active");
    }
    button.textContent = `Set ${setNumber}`;
    button.addEventListener("click", async () => {
      state.selectedSet = setNumber;
      renderSetPills(setNumbers);
      await loadDashboardData();
    });
    wrap.appendChild(button);
  });
}

function bestByColumn(rows) {
  const best = {};
  Object.keys(rows[0] || {}).forEach((key) => {
    if (key === "player_name" || key === "player_id") {
      return;
    }
    best[key] = Math.max(...rows.map((row) => Number(row[key] || 0)));
  });
  return best;
}

async function renderTable(summary, totals) {
  const table = document.getElementById("dashboard-table");
  let source = [];
  if (state.dashboardMode === "by-set") {
    const setData = await api(
      `/api/match/${state.matchId}/set/${state.selectedSet}`
    );
    source = state.players.map((player) => ({
      player_name: player.name,
      player_id: player.player_id,
      ...(setData[player.player_id]?.stats || {}),
    }));
  } else {
    source = state.players.map((player) => ({
      player_name: player.name,
      player_id: player.player_id,
      ...(totals[player.player_id] || {}),
    }));
  }
  const sourceForBest = source.map((row) => ({
    ...row,
    attacks: Number(row.kills || 0) + Number(row.attack_errors || 0) + Number(row.attacks || 0),
    serve_attempts: Number(row.aces || 0) + Number(row.serve_errors || 0) + Number(row.serve_attempts || 0),
  }));
  const best = bestByColumn(sourceForBest);
  let head = "<tr><th class='sticky-name'>Player</th>";
  STAT_ORDER.forEach((stat) => {
    const labelMap = {
      attacks: "ATT",
      serve_attempts: "Att",
    };
    head += `<th>${labelMap[stat] || stat.replace("_", " ")}</th>`;
  });
  head += "</tr>";
  let body = "";
  source.forEach((row) => {
    body += `<tr><td class="sticky-name"><span class="badge">#${(
      state.players.find((p) => p.player_id === row.player_id)?.number || "?"
    )}</span> ${row.player_name}</td>`;
    STAT_ORDER.forEach((stat) => {
      let value = Number(row[stat] || 0);
      if (stat === "attacks") {
        value = Number(row.kills || 0) + Number(row.attack_errors || 0) + Number(row.attacks || 0);
      } else if (stat === "serve_attempts") {
        value = Number(row.aces || 0) + Number(row.serve_errors || 0) + Number(row.serve_attempts || 0);
      }
      const css = value === best[stat] && value > 0 ? "best-cell" : "";
      body += `<td class="${css}">${statCell(value)}</td>`;
    });
    body += "</tr>";
  });
  table.innerHTML = `<thead>${head}</thead><tbody>${body}</tbody>`;

  renderMetrics(summary.players);
}

function renderMetrics(playersMap) {
  const table = document.getElementById("metrics-table");
  const metricKeys = [
    "hitting_efficiency",
    "kill_percentage",
    "ace_percentage",
    "serve_error_percentage",
    "kills_per_set",
    "assists_per_set",
    "blocks_per_set",
    "aces_per_set",
    "digs_per_set",
    "passing_average",
  ];
  const rows = Object.entries(playersMap).map(([id, values]) => ({
    player_id: id,
    ...values,
  }));
  const best = bestByColumn(
    rows.map((row) => {
      const output = { player_name: row.player_name };
      metricKeys.forEach((key) => { output[key] = Number(row[key] || 0); });
      return output;
    })
  );
  let head = "<tr><th>Player</th>";
  metricKeys.forEach((key) => {
    head += `<th>${key.replace("_", " ")}</th>`;
  });
  head += "</tr>";
  let body = "";
  rows.forEach((row) => {
    body += `<tr><td>${row.player_name}</td>`;
    metricKeys.forEach((key) => {
      const value = Number(row[key] || 0);
      const styleClass = metricClass(key, value);
      const bestClass = value === best[key] && value > 0 ? "best-cell" : "";
      const shown = value === 0 ? "—" : value.toFixed(3);
      body += `<td class="metrics-number ${styleClass} ${bestClass}">${shown}</td>`;
    });
    body += "</tr>";
  });
  table.innerHTML = `<thead>${head}</thead><tbody>${body}</tbody>`;
}

async function exportCsv() {
  if (!state.matchId) {
    showToast("Start a match before export.");
    return;
  }
  const rows = await api(`/api/match/${state.matchId}/roster`);
  const headers = ["player_name", "set", ...STAT_ORDER];
  const lines = [headers.join(",")];
  rows.forEach((row) => {
    Object.keys(row)
      .filter((key) => key.startsWith("set_"))
      .forEach((setKey) => {
        const stats = row[setKey] || {};
        const line = [row.player_name, setKey];
        STAT_ORDER.forEach((stat) => line.push(String(stats[stat] || 0)));
        lines.push(line.join(","));
      });
    const totalStats = row.total || {};
    const totalLine = [row.player_name, "total"];
    STAT_ORDER.forEach((stat) => totalLine.push(String(totalStats[stat] || 0)));
    lines.push(totalLine.join(","));
  });
  const blob = new Blob([lines.join("\n")], { type: "text/csv" });
  const href = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = href;
  link.download = "volley_stats_export.csv";
  link.click();
  URL.revokeObjectURL(href);
}

function activateMainTab(tabName) {
  state.dashboardMode = tabName;
  document.querySelectorAll(".tab-btn").forEach((button) => {
    button.classList.toggle("active", button.dataset.tab === tabName);
  });
  document.getElementById("screen-live").classList.toggle(
    "active",
    tabName === "live"
  );
  document.getElementById("screen-dashboard").classList.toggle(
    "active",
    tabName !== "live"
  );
  const resultsPanel = document.getElementById("match-results-panel");
  resultsPanel.classList.toggle("hidden", tabName !== "results");
  document.getElementById("set-pills").classList.toggle("hidden", tabName === "results");
  document.getElementById("dashboard-table").classList.toggle("hidden", tabName === "results");
  document.getElementById("metrics-table").classList.toggle("hidden", tabName === "results");
  document.getElementById("export-btn").closest(".card").classList.toggle("hidden", tabName === "results");
}

function bindEvents() {
  document.getElementById("add-player-form")
    .addEventListener("submit", (event) => {
      addPlayer(event).catch((error) => showToast(error.message));
    });
  document.getElementById("start-match-btn")
    .addEventListener("click", () => startMatch().catch((e) => showToast(e.message)));
  document.getElementById("next-set-btn")
    .addEventListener("click", () => nextSet().catch((e) => showToast(e.message)));
  document.getElementById("end-match-btn")
    .addEventListener("click", () => endMatch().catch((e) => showToast(e.message)));
  document.getElementById("undo-btn")
    .addEventListener("click", () => undoLast().catch((e) => showToast(e.message)));
  document.getElementById("toggle-action-log")
    .addEventListener("click", () => {
      document.getElementById("action-log-panel").classList.toggle("hidden");
    });
  document.getElementById("export-btn")
    .addEventListener("click", () => exportCsv().catch((e) => showToast(e.message)));

  document.querySelectorAll("[data-stat]").forEach((button) => {
    button.addEventListener("click", () => {
      recordStat(button.dataset.stat, button).catch((error) => {
        showToast(error.message);
      });
    });
  });

  document.querySelectorAll(".tab-btn").forEach((button) => {
    button.addEventListener("click", async () => {
      activateMainTab(button.dataset.tab);
      if (button.dataset.tab !== "live") {
        await loadDashboardData();
      }
    });
  });
}

async function initialize() {
  bindEvents();
  await loadPlayers();
  renderSelectedPlayerHeader();
  renderStatButtonTallies();
  renderMiniScoreboard();
  renderLastAction();
  renderActionLog();
  updateUndoButtonState();
}

initialize().catch((error) => showToast(error.message));
