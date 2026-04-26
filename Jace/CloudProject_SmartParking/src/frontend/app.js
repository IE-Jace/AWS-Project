// =========================================================================
// FILL THESE IN AFTER YOU CREATE COGNITO + API GATEWAY (Phase 2 + Phase 7).
// =========================================================================
const COGNITO_DOMAIN = "https://spms-<suffix>.auth.eu-west-1.amazoncognito.com";
const COGNITO_CLIENT_ID = "<COGNITO_APP_CLIENT_ID>";
const REDIRECT_URI = window.location.origin + "/callback";
const API_BASE = "https://<API_ID>.execute-api.eu-west-1.amazonaws.com/prod";
// =========================================================================

const $ = (sel) => document.querySelector(sel);
let token = null;
let selected = null;

function authUrl() {
  const params = new URLSearchParams({
    client_id: COGNITO_CLIENT_ID,
    response_type: "token",
    scope: "openid email profile",
    redirect_uri: REDIRECT_URI,
  });
  return `${COGNITO_DOMAIN}/oauth2/authorize?${params.toString()}`;
}

function logoutUrl() {
  const params = new URLSearchParams({
    client_id: COGNITO_CLIENT_ID,
    logout_uri: window.location.origin + "/",
  });
  return `${COGNITO_DOMAIN}/logout?${params.toString()}`;
}

function readTokenFromHash() {
  if (!window.location.hash) return null;
  const h = new URLSearchParams(window.location.hash.slice(1));
  const t = h.get("id_token") || h.get("access_token");
  if (t) {
    sessionStorage.setItem("spms_token", t);
    history.replaceState({}, "", window.location.pathname);
  }
  return t || sessionStorage.getItem("spms_token");
}

async function api(path, opts = {}) {
  const r = await fetch(API_BASE + path, {
    ...opts,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: "Bearer " + token } : {}),
      ...(opts.headers || {}),
    },
  });
  if (!r.ok) {
    const text = await r.text();
    throw new Error(`HTTP ${r.status}: ${text}`);
  }
  if (r.status === 204) return null;
  return r.json();
}

async function loadLots() {
  const city = $("#city").value.trim();
  const data = await api(`/lots?city=${encodeURIComponent(city)}`);
  const c = $("#lots");
  c.innerHTML = "";
  for (const lot of data.lots) {
    const card = document.createElement("div");
    card.className = "lot-card";
    card.innerHTML = `<strong>${lot.name}</strong><br>
      <small>${lot.address || ""}</small><br>
      <span>${lot.freeSpaces} / ${lot.totalSpaces} free</span>`;
    card.onclick = () => loadLot(lot.lotId);
    c.appendChild(card);
  }
}

async function loadLot(lotId) {
  const data = await api(`/lots/${lotId}`);
  $("#lot-detail").hidden = false;
  $("#lot-name").textContent = data.name;
  $("#lot-address").textContent = data.address || "";
  const grid = $("#grid");
  grid.innerHTML = "";
  for (const s of data.spaces) {
    const el = document.createElement("div");
    el.className = `space ${s.status}`;
    el.textContent = s.spaceId;
    if (s.status === "FREE") {
      el.onclick = () => {
        document.querySelectorAll(".space.selected").forEach((x) => x.classList.remove("selected"));
        el.classList.add("selected");
        selected = { lotId, spaceId: s.spaceId };
        $("#sel-space").textContent = `${lotId} / ${s.spaceId}`;
        $("#reserve-panel").hidden = false;
      };
    }
    grid.appendChild(el);
  }
  const def = new Date(Date.now() + 5 * 60 * 1000);
  $("#end").value = def.toISOString().slice(0, 16);
}

async function reserve() {
  if (!selected) return;
  $("#msg").textContent = "Reserving...";
  $("#msg").className = "";
  const endIso = new Date($("#end").value).toISOString();
  try {
    const r = await api("/reservations", {
      method: "POST",
      body: JSON.stringify({ ...selected, end: endIso }),
    });
    $("#msg").textContent = `Reservation ${r.reservationId} confirmed.`;
    $("#msg").className = "ok";
    await loadLot(selected.lotId);
    await loadMyBookings();
  } catch (e) {
    $("#msg").textContent = e.message;
    $("#msg").className = "err";
  }
}

async function loadMyBookings() {
  try {
    const r = await api("/reservations/me");
    const list = $("#my-list");
    list.innerHTML = "";
    for (const b of r.reservations) {
      const li = document.createElement("li");
      li.className = b.status;
      li.innerHTML = `<span>${b.lotId}/${b.spaceId} until ${b.end} <em>(${b.status})</em></span>`;
      if (b.status === "ACTIVE") {
        const btn = document.createElement("button");
        btn.textContent = "Cancel";
        btn.onclick = async () => {
          await api(`/reservations/${b.reservationId}`, { method: "DELETE" });
          await loadMyBookings();
          if (selected) await loadLot(selected.lotId);
        };
        li.appendChild(btn);
      }
      list.appendChild(li);
    }
  } catch (_e) { /* not signed in yet */ }
}

window.addEventListener("DOMContentLoaded", () => {
  token = readTokenFromHash();
  if (token) {
    $("#signin").hidden = true;
    $("#signout").hidden = false;
    try {
      const claims = JSON.parse(atob(token.split(".")[1]));
      $("#who").textContent = claims.email || "signed in";
    } catch {}
    loadLots();
    loadMyBookings();
  } else {
    $("#signin").onclick = () => (window.location.href = authUrl());
  }
  $("#signout").onclick = () => {
    sessionStorage.removeItem("spms_token");
    window.location.href = logoutUrl();
  };
  $("#go").onclick = loadLots;
  $("#reserve").onclick = reserve;
});
