(() => {
  const $ = (selector, root = document) => root.querySelector(selector);
  const state = { user: null, csrfToken: null, toastTimer: null };

  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (char) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[char]);
  }

  async function api(url, options = {}) {
    const headers = new Headers(options.headers || {});
    if (state.csrfToken && options.method && options.method !== "GET") {
      headers.set("X-CSRF-Token", state.csrfToken);
    }
    const response = await fetch(url, { ...options, headers, credentials: "same-origin" });
    const data = response.headers.get("content-type")?.includes("application/json")
      ? await response.json() : {};
    if (!response.ok) throw new Error(data.error || "No fue posible completar la solicitud.");
    return data;
  }

  function toast(message, type = "success") {
    const element = $("#toast");
    element.textContent = message;
    element.className = `toast ${type}`;
    window.clearTimeout(state.toastTimer);
    state.toastTimer = window.setTimeout(() => element.classList.add("hidden"), 4400);
  }

  function setUser(user) {
    state.user = user;
    state.csrfToken = user?.csrfToken || null;
    $("#logout-button").classList.toggle("hidden", !user);
    $("#access-link").classList.toggle("hidden", Boolean(user));
    $("#auth-panel").classList.toggle("hidden", Boolean(user));
    $("#dashboard").classList.toggle("hidden", !user);
    $("#user-avatar").textContent = (user?.breederName || user?.email || "H").slice(0, 1).toUpperCase();
    if (!user) {
      $("#breeder-panel").classList.add("hidden");
      $("#admin-panel").classList.add("hidden");
      return;
    }
    const isAdmin = user.role === "admin";
    $("#dashboard-eyebrow").textContent = isAdmin ? "ADMINISTRACIÓN" : `CRIADERO · ${user.breederName}`;
    $("#dashboard-title").textContent = isAdmin ? "Revisión de registros" : "Mis ejemplares";
    $("#breeder-panel").classList.toggle("hidden", isAdmin);
    $("#admin-panel").classList.toggle("hidden", !isAdmin);
    if (isAdmin) loadPending();
    else loadMyAnimals();
  }

  function statusLabel(status) {
    return {
      pending: ["En revisión", "pending"],
      approved: ["Aprobado", "approved"],
      rejected: ["Rechazado", "rejected"],
    }[status] || [status, ""];
  }

  function animalCard(animal, admin = false) {
    const [label, className] = statusLabel(animal.status);
    const card = document.createElement("article");
    card.className = "animal-card";
    const image = document.createElement("img");
    image.className = "animal-thumb";
    image.src = animal.imageUrl;
    image.alt = `Fotografía de ${animal.name}`;
    image.loading = "lazy";
    const body = document.createElement("div");
    body.className = "animal-info";
    body.innerHTML = `
      <div class="animal-topline"><strong>${escapeHtml(animal.name)}</strong><span class="status ${className}">${label}</span></div>
      <p>${escapeHtml(animal.species)} · ${escapeHtml(animal.breed)} · ${escapeHtml(animal.sex)}</p>
      ${admin ? `<p class="owner-line">Criadero: ${escapeHtml(animal.breederName)}</p>` : ""}
      ${animal.reviewNote ? `<p class="review-note">${escapeHtml(animal.reviewNote)}</p>` : ""}
      ${animal.recordHash ? `<button class="hash-button" type="button" data-verify="${escapeHtml(animal.id)}">Ver certificado <span>→</span></button>` : ""}
      ${admin ? `<div class="review-actions"><button class="button button-primary small" type="button" data-decision="approve" data-id="${escapeHtml(animal.id)}">Aprobar</button><button class="button button-danger small" type="button" data-decision="reject" data-id="${escapeHtml(animal.id)}">Rechazar</button></div>` : ""}
    `;
    card.append(image, body);
    return card;
  }

  async function loadMyAnimals() {
    try {
      const { animals } = await api("/api/animals");
      $("#record-count").textContent = String(animals.length);
      const list = $("#my-animals");
      list.replaceChildren();
      if (!animals.length) {
        list.innerHTML = '<p class="empty-state">Aún no tienes ejemplares registrados. Completa el formulario para comenzar.</p>';
        return;
      }
      animals.forEach((animal) => list.append(animalCard(animal)));
    } catch (error) {
      toast(error.message, "error");
    }
  }

  async function loadPending() {
    try {
      const { animals } = await api("/api/admin/pending");
      const list = $("#pending-animals");
      list.replaceChildren();
      if (!animals.length) {
        list.innerHTML = '<p class="empty-state">No hay registros pendientes de revisión.</p>';
        return;
      }
      animals.forEach((animal) => list.append(animalCard(animal, true)));
    } catch (error) {
      toast(error.message, "error");
    }
  }

  function displayCertificate(animal, verification) {
    const result = $("#verify-result");
    const hash = animal.recordHash || "";
    const isOnChain = verification === "blockchain";
    const explorerBase = {
      11155111: "https://sepolia.etherscan.io/tx/",
      80002: "https://amoy.polygonscan.com/tx/",
    }[animal.chainId];
    const transaction = isOnChain && animal.txHash
      ? (explorerBase
        ? `<a href="${explorerBase}${encodeURIComponent(animal.txHash)}" target="_blank" rel="noreferrer">Explorar transacción ↗</a>`
        : `<code>${escapeHtml(animal.txHash)}</code>`)
      : "";
    result.innerHTML = `
      <article class="certificate">
        <div class="certificate-photo"><img src="${escapeHtml(animal.imageUrl)}" alt="Fotografía de ${escapeHtml(animal.name)}"></div>
        <div class="certificate-main">
          <div class="certificate-heading"><span class="valid-mark">✓</span><div><span class="eyebrow">${isOnChain ? "BLOCKCHAIN VERIFICADO" : "CERTIFICADO DEMO LOCAL"}</span><h3>${escapeHtml(animal.name)}</h3></div></div>
          <p>${escapeHtml(animal.species)} · ${escapeHtml(animal.breed)} · ${escapeHtml(animal.sex)}</p>
          <div class="certificate-details">
            <span><small>NACIMIENTO</small>${escapeHtml(animal.birthDate)}</span>
            <span><small>CRIADERO</small>${escapeHtml(animal.breederName || "No especificado")}</span>
            <span><small>PADRE</small>${escapeHtml(animal.genealogy.father)}</span>
            <span><small>MADRE</small>${escapeHtml(animal.genealogy.mother)}</span>
          </div>
          <div class="hash-row"><span>SELLO SHA-256</span><code>${escapeHtml(hash)}</code></div>
          ${isOnChain ? `<div class="chain-proof"><span>RED / BLOQUE <b>${escapeHtml(animal.chainId)} / ${animal.blockNumber == null ? "confirmado" : escapeHtml(animal.blockNumber)}</b></span>${transaction}</div>` : ""}
          <p class="certificate-disclaimer">${isOnChain ? "Hash contrastado con el contrato inteligente desplegado." : "Modo local: no se consultó una red blockchain."}</p>
        </div>
        <div class="certificate-qr"><img src="/api/public/animals/${encodeURIComponent(animal.id)}/qr.png" alt="Código QR para consultar este certificado"><small>ESCANEA PARA VERIFICAR</small></div>
      </article>`;
    result.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  $("#login-tab").addEventListener("click", () => {
    $("#login-tab").classList.add("active");
    $("#signup-tab").classList.remove("active");
    $("#login-tab").setAttribute("aria-selected", "true");
    $("#signup-tab").setAttribute("aria-selected", "false");
    $("#login-form").classList.remove("hidden");
    $("#signup-form").classList.add("hidden");
  });
  $("#signup-tab").addEventListener("click", () => {
    $("#signup-tab").classList.add("active");
    $("#login-tab").classList.remove("active");
    $("#signup-tab").setAttribute("aria-selected", "true");
    $("#login-tab").setAttribute("aria-selected", "false");
    $("#signup-form").classList.remove("hidden");
    $("#login-form").classList.add("hidden");
  });

  $("#login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    try {
      const { user } = await api("/api/auth/login", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: form.get("email"), password: form.get("password") }),
      });
      setUser(user);
      toast("Has iniciado sesión.");
      $("#access-card").scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (error) {
      toast(error.message, "error");
    }
  });

  $("#signup-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    try {
      const { user } = await api("/api/auth/signup", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          breederName: form.get("breederName"),
          email: form.get("email"),
          password: form.get("password"),
        }),
      });
      setUser(user);
      toast("Tu cuenta está lista. Ya puedes registrar ejemplares.");
    } catch (error) {
      toast(error.message, "error");
    }
  });

  $("#logout-button").addEventListener("click", async () => {
    try {
      await api("/api/auth/logout", { method: "POST" });
      setUser(null);
      toast("Sesión cerrada.");
    } catch (error) {
      toast(error.message, "error");
    }
  });

  $("#animal-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    form.set("genealogy", JSON.stringify({
      father: form.get("father"),
      mother: form.get("mother"),
    }));
    try {
      await api("/api/animals", { method: "POST", body: form });
      event.currentTarget.reset();
      toast("Registro enviado. Quedará visible después de la revisión administrativa.");
      loadMyAnimals();
    } catch (error) {
      toast(error.message, "error");
    }
  });

  $("#pending-animals").addEventListener("click", async (event) => {
    const button = event.target.closest("[data-decision]");
    if (!button) return;
    const decision = button.dataset.decision;
    const note = decision === "reject" ? window.prompt("Motivo del rechazo (opcional):") : "";
    if (decision === "reject" && note === null) return;
    button.disabled = true;
    try {
      const { animal } = await api(`/api/admin/animals/${encodeURIComponent(button.dataset.id)}/decision`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ decision, note }),
      });
      toast(decision === "approve"
        ? (animal.chainId ? "Registro aprobado y anclado en la blockchain." : "Registro aprobado en modo local; no se ancló en blockchain.")
        : "Registro rechazado.");
      loadPending();
    } catch (error) {
      button.disabled = false;
      toast(error.message, "error");
    }
  });

  document.addEventListener("click", (event) => {
    const button = event.target.closest("[data-verify]");
    if (!button) return;
    $("#verify-query").value = button.dataset.verify;
    $("#verify-form").requestSubmit();
  });

  $("#verify-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const query = $("#verify-query").value.trim();
    const result = $("#verify-result");
    result.innerHTML = '<div class="loading-state">Consultando registro…</div>';
    try {
      const { animal, verification } = await api(`/api/public/animals/${encodeURIComponent(query)}`);
      displayCertificate(animal, verification);
    } catch (error) {
      result.innerHTML = `<div class="not-found"><span>—</span><div><strong>Certificado no encontrado</strong><p>${escapeHtml(error.message)}</p></div></div>`;
    }
  });

  async function start() {
    if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
    try {
      const { user } = await api("/api/auth/me");
      if (user) setUser(user);
    } catch (_error) {}
    const verify = new URLSearchParams(window.location.search).get("verify");
    if (verify) {
      $("#verify-query").value = verify;
      $("#verify-form").requestSubmit();
      $("#verificar").scrollIntoView({ block: "start" });
    }
  }

  start();
})();
