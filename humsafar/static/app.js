/* ================================================================
   Humsafar — App Logic
   ================================================================ */

// ---- State -------------------------------------------------------
const state = {
  interests: [],
  budget: 30000,
  radiusKm: 350,
  tripValue: 3,
  tripUnit: "days",
  candidates: [],
  selectedDestination: null,
  userInput: null,
};

// ---- DOM refs ----------------------------------------------------
const screens = {
  hero:      document.getElementById("hero"),
  shortlist: document.getElementById("shortlist-screen"),
  plan:      document.getElementById("plan-screen"),
};

const $ = id => document.getElementById(id);

// ================================================================
//  SCREEN MANAGEMENT
// ================================================================
function showScreen(name) {
  Object.entries(screens).forEach(([k, el]) => {
    if (!el) return;
    if (k === name) {
      el.classList.remove("hidden");
      el.classList.add("screen");
    } else {
      el.classList.add("hidden");
      el.classList.remove("screen");
    }
  });
  window.scrollTo({ top: 0, behavior: "smooth" });
}

// ================================================================
//  INTEREST CHIPS
// ================================================================
document.querySelectorAll(".chip").forEach(chip => {
  chip.addEventListener("click", () => {
    const val = chip.dataset.value;
    if (chip.classList.contains("active")) {
      chip.classList.remove("active");
      state.interests = state.interests.filter(i => i !== val);
    } else {
      chip.classList.add("active");
      state.interests.push(val);
    }
  });
});

// ================================================================
//  SLIDER
// ================================================================
const radiusSlider = $("radius-slider");
const radiusLabel  = $("radius-label");

radiusSlider.addEventListener("input", () => {
  state.radiusKm = parseInt(radiusSlider.value);
  radiusLabel.textContent = `${state.radiusKm} km`;
});

// ================================================================
//  UNIT TOGGLE (hours / days)
// ================================================================
document.querySelectorAll(".unit-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".unit-btn").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    state.tripUnit = btn.dataset.unit;
  });
});

// ================================================================
//  FIND DESTINATIONS
// ================================================================
$("find-btn").addEventListener("click", async () => {
  // Validate
  if (state.interests.length === 0) {
    setStatus("Please pick at least one interest.", true); return;
  }
  const budget = parseFloat($("budget-input").value);
  if (!budget || budget <= 0) {
    setStatus("Please enter a valid budget.", true); return;
  }
  const tripValue = parseFloat($("trip-value").value);
  if (!tripValue || tripValue <= 0) {
    setStatus("Please enter your trip length.", true); return;
  }

  state.budget   = budget;
  state.tripValue = tripValue;
  state.userInput = {
    interests:  state.interests,
    budget:     state.budget,
    radius_km:  state.radiusKm,
    time_span:  `${state.tripValue} ${state.tripUnit}`,
  };

  setStatus("Finding the best destinations for you...");
  $("find-btn").disabled = true;

  try {
    const res = await fetch("/api/match", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(state.userInput),
    });
    const data = await res.json();

    if (data.error) { setStatus(data.error, true); return; }
    if (!data.length) {
      setStatus("No destinations matched. Try widening your distance or budget.", true);
      return;
    }

    state.candidates = data;
    state.selectedDestination = data[0].name;
    renderShortlist(data);
    showScreen("shortlist");

  } catch (err) {
    setStatus("Connection error. Is the server running?", true);
    console.error(err);
  } finally {
    $("find-btn").disabled = false;
  }
});

function setStatus(msg, isError = false) {
  const bar = $("status-bar");
  bar.textContent = msg;
  bar.className = isError ? "error" : "";
}

// ================================================================
//  DYNAMIC THEME ACCENT HANDLING
// ================================================================
function setThemeAccent(primaryType) {
  const tLower = (primaryType || "").toLowerCase();
  let color = "#0fa374"; // default forest green
  let dim = "rgba(15, 163, 116, 0.08)";
  let glow = "rgba(15, 163, 116, 0.15)";

  if (tLower.includes("mountain")) {
    color = "var(--theme-mountains)";
    dim = "var(--theme-mountains-dim)";
    glow = "var(--theme-mountains-glow)";
  } else if (tLower.includes("river") || tLower.includes("lake")) {
    color = "var(--theme-rivers)";
    dim = "var(--theme-rivers-dim)";
    glow = "var(--theme-rivers-glow)";
  } else if (tLower.includes("forest") || tLower.includes("meadow")) {
    color = "var(--theme-forest)";
    dim = "var(--theme-forest-dim)";
    glow = "var(--theme-forest-glow)";
  } else if (tLower.includes("beach") || tLower.includes("coast") || tLower.includes("port")) {
    color = "var(--theme-beach)";
    dim = "var(--theme-beach-dim)";
    glow = "var(--theme-beach-glow)";
  } else if (tLower.includes("histor") || tLower.includes("culture")) {
    color = "var(--theme-historical)";
    dim = "var(--theme-historical-dim)";
    glow = "var(--theme-historical-glow)";
  } else if (tLower.includes("adventure") || tLower.includes("trekking")) {
    color = "var(--theme-adventure)";
    dim = "var(--theme-adventure-dim)";
    glow = "var(--theme-adventure-glow)";
  }

  document.documentElement.style.setProperty("--accent", color);
  document.documentElement.style.setProperty("--accent-dim", dim);
  document.documentElement.style.setProperty("--accent-glow", glow);
}

function resetThemeAccent() {
  document.documentElement.style.setProperty("--accent", "#0fa374");
  document.documentElement.style.setProperty("--accent-dim", "rgba(15, 163, 116, 0.08)");
  document.documentElement.style.setProperty("--accent-glow", "rgba(15, 163, 116, 0.15)");
}

// ================================================================
//  RENDER SHORTLIST CARDS
// ================================================================
function renderShortlist(candidates) {
  const grid = $("cards-grid");
  grid.innerHTML = "";

  candidates.forEach((c, idx) => {
    const card = document.createElement("div");
    card.className = "dest-card" + (idx === 0 ? " selected" : "");
    card.dataset.name = c.name;

    const tags  = (c.type || []).join(" · ") || "Pakistan";
    const region = c.type?.[0] || "Pakistan";
    const distBadge = c.distance_km >= 0
      ? `<span class="badge badge-distance">
           <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg>
           ~${c.distance_km} km
         </span>`
      : "";

    const tierMap = { Low: "Budget-friendly", Mid: "Mid-range", High: "Premium" };
    const tier = tierMap[c.budget_range] || c.budget_range || "";

    const typeBadges = (c.type || []).map(t => {
      const tLower = t.toLowerCase();
      let badgeClass = "badge-generic";
      if (tLower.includes("mountain")) badgeClass = "badge-mountains";
      else if (tLower.includes("river") || tLower.includes("lake")) badgeClass = "badge-rivers";
      else if (tLower.includes("forest") || tLower.includes("meadow")) badgeClass = "badge-forest";
      else if (tLower.includes("beach") || tLower.includes("coast") || tLower.includes("port")) badgeClass = "badge-beach";
      else if (tLower.includes("histor") || tLower.includes("culture")) badgeClass = "badge-historical";
      else if (tLower.includes("adventure") || tLower.includes("trekking")) badgeClass = "badge-adventure";
      return `<span class="badge ${badgeClass}">${t}</span>`;
    }).join(" ");

    const photoHtml = c.image_url
      ? `<img src="${c.image_url}" alt="${c.name}" loading="lazy">`
      : `<div class="no-photo">
           <svg width="40" height="40" viewBox="0 0 24 24" fill="rgba(255,255,255,0.1)" stroke="rgba(255,255,255,0.2)" stroke-width="1.5"><path d="m8 4 4 8 3-3 5 11H4z"/></svg>
         </div>`;

    card.innerHTML = `
      <div class="dest-card__photo">
        ${photoHtml}
        <div class="dest-card__region">${region}</div>
        <div class="dest-card__selected-badge">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#000" stroke-width="3"><polyline points="20 6 9 17 4 12"/></svg>
        </div>
      </div>
      <div class="dest-card__body">
        <div class="dest-card__name">${c.name}</div>
        <div class="dest-card__tags">${tags}</div>
        <div class="dest-card__badges">
          ${distBadge}
          ${tier ? `<span class="badge badge-budget">${tier}</span>` : ""}
          ${typeBadges}
        </div>
      </div>`;

    card.addEventListener("click", () => selectCard(c.name));
    grid.appendChild(card);
  });

  // Set theme accent for the first candidate by default
  if (candidates.length > 0 && candidates[0].type && candidates[0].type.length > 0) {
    setThemeAccent(candidates[0].type[0]);
  }

  // Update shortlist header count
  const validDists = candidates.filter(c => c.distance_km >= 0).map(c => c.distance_km);
  const outOfRange = validDists.length > 0 && validDists.every(d => d > state.radiusKm);

  if (outOfRange) {
    const minDist = Math.min(...validDists);
    $("shortlist-count").innerHTML = `
      <span style="color: #b45309; font-weight: 600; display: inline-flex; align-items: center; gap: 6px; background: rgba(180, 83, 9, 0.08); padding: 8px 16px; border-radius: 99px; margin-bottom: 12px; font-size: 0.88rem;">
        ⚠️ The closest matches for your interests are farther than your ${state.radiusKm} km range (the nearest is ~${minDist} km away).
      </span><br>
      Here they are — pick one to continue.`;
  } else {
    const count = candidates.length;
    $("shortlist-count").textContent = `Found ${count} destination${count !== 1 ? "s" : ""} for you. Pick one to continue.`;
  }
}

function selectCard(name) {
  state.selectedDestination = name;
  document.querySelectorAll(".dest-card").forEach(c => {
    c.classList.toggle("selected", c.dataset.name === name);
  });

  // Find candidate type and update theme
  const candidate = state.candidates.find(c => c.name === name);
  if (candidate && candidate.type && candidate.type.length > 0) {
    setThemeAccent(candidate.type[0]);
  }
}

// ================================================================
//  BACK BUTTON (shortlist → search)
// ================================================================
$("back-btn").addEventListener("click", () => {
  showScreen("hero");
  setStatus("");
  resetThemeAccent();
});

// ================================================================
//  PLAN MY TRIP
// ================================================================
$("plan-btn").addEventListener("click", () => {
  if (!state.selectedDestination) {
    alert("Please select a destination first.");
    return;
  }
  startPlan();
});

function startPlan() {
  showScreen("plan");
  $("plan-destination-name").textContent = state.selectedDestination;
  $("plan-body").classList.remove("visible");
  $("plan-status").classList.remove("hidden");
  $("plan-status-text").textContent = "Preparing your trip plan...";
  $("plan-back-btn").classList.add("hidden");

  // Reset steps
  setStep(1);

  const body = JSON.stringify({
    destination: state.selectedDestination,
    user_input:  state.userInput,
  });

  fetch("/api/plan", {
    method:  "POST",
    headers: { "Content-Type": "application/json" },
    body,
  }).then(res => {
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    function pump() {
      reader.read().then(({ done, value }) => {
        if (done) return;
        buffer += decoder.decode(value, { stream: true });

        // SSE lines come as  data: {...}\n\n
        const lines = buffer.split("\n\n");
        buffer = lines.pop(); // keep incomplete chunk

        lines.forEach(line => {
          const trimmed = line.replace(/^data: /, "").trim();
          if (!trimmed) return;
          try {
            handleSSE(JSON.parse(trimmed));
          } catch (e) {
            console.warn("SSE parse error", e, trimmed);
          }
        });

        pump();
      });
    }
    pump();
  }).catch(err => {
    $("plan-status-text").textContent = "Connection error while loading plan.";
    console.error(err);
  });
}

function handleSSE(event) {
  if (event.type === "status") {
    $("plan-status-text").textContent = event.message;
    if (event.step) setStep(event.step);
  } else if (event.type === "plan") {
    renderPlan(event.plan);
  } else if (event.type === "error") {
    $("plan-status-text").textContent = "Error: " + event.message;
    $("plan-status").style.borderLeftColor = "#ff6b6b";
    $("plan-status").style.color = "#ff6b6b";
  } else if (event.type === "done") {
    $("plan-status").classList.add("hidden");
    $("plan-body").classList.add("visible");
    $("plan-back-btn").classList.remove("hidden");
    setStep(3, true);
  }
}

// ================================================================
//  STEPS BAR
// ================================================================
function setStep(activeStep, allDone = false) {
  for (let i = 1; i <= 3; i++) {
    const el = $(`step-${i}`);
    if (!el) continue;
    el.classList.remove("active", "done");
    if (allDone) {
      el.classList.add("done");
    } else if (i < activeStep) {
      el.classList.add("done");
    } else if (i === activeStep) {
      el.classList.add("active");
    }
  }
}

// ================================================================
//  RENDER PLAN
// ================================================================
// ================================================================
//  HELPER: SPLIT ITINERARY INTO DAYS FOR CARDS
// ================================================================
function splitItineraryIntoDays(md) {
  const lines = md.split("\n");
  const days = [];
  let currentDay = null;
  let currentContent = [];
  let introLines = [];
  let practicalNotesLines = [];
  let isInsidePracticalNotes = false;

  const dayHeaderRegex = /^(?:#{1,6}\s+|\*\*|)(Day\s+\d+)(?::|\*\*|\s+-\s+|\s+|$)(.*)/i;
  const notesHeaderRegex = /^(?:[-*+]\s+)?(?:#{1,6}\s+|\*\*|)(Practical\s+Notes|Getting\s+around|Travel\s+Tips)(?::|\*\*|\s+-\s+|\s+|$)/i;

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();
    
    if (line.match(notesHeaderRegex)) {
      isInsidePracticalNotes = true;
      continue;
    }

    const match = line.match(dayHeaderRegex);

    if (match) {
      isInsidePracticalNotes = false;
      if (currentDay) {
        days.push({
          title: currentDay,
          content: currentContent.join("\n")
        });
        currentContent = [];
      } else if (introLines.length > 0) {
        // Skip Overview card entirely
      }
      const dayNumStr = match[1];
      let rest = match[2].replace(/\*\*$/, "").trim();
      rest = rest.replace(/^[:\-\s]+/, "").trim();
      currentDay = rest ? `${dayNumStr}: ${rest}` : dayNumStr;
    } else {
      if (isInsidePracticalNotes) {
        practicalNotesLines.push(lines[i]);
      } else if (currentDay) {
        currentContent.push(lines[i]);
      } else {
        introLines.push(lines[i]);
      }
    }
  }

  if (currentDay) {
    days.push({
      title: currentDay,
      content: currentContent.join("\n")
    });
  } else if (introLines.length > 0 && days.length === 0) {
    days.push({
      title: "Itinerary Plan",
      content: introLines.join("\n")
    });
  }

  return {
    days: days,
    practicalNotes: practicalNotesLines.join("\n").trim()
  };
}

// ================================================================
//  HELPER: INITIALIZE SCROLL-DRIVEN ENTRANCE ANIMATIONS
// ================================================================
function initScrollAnimations() {
  if (typeof IntersectionObserver === "undefined") {
    document.querySelectorAll(".scroll-reveal").forEach(el => {
      el.classList.add("active");
    });
    return;
  }
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add("active");
      }
    });
  }, {
    threshold: 0.05,
    rootMargin: "0px 0px -40px 0px"
  });

  document.querySelectorAll(".scroll-reveal").forEach(el => {
    observer.observe(el);
  });
}

// ================================================================
//  GLOBAL IMAGE FALLBACK HANDLER
// ================================================================
window.imageFallback = function(img, fallbackUrl) {
  // Avoid infinite loops if fallback also fails
  img.onerror = () => {
    const parent = img.parentNode;
    if (parent) {
      parent.classList.add('no-image');
    }
    img.remove();
  };
  img.src = fallbackUrl;
};

// ================================================================
//  HELPER: RENDER IMAGE CARDS GRID
// ================================================================
function renderImageCards(items, iconSvg) {
  return `
    <div class="image-cards-grid">
      ${items.map(item => {
        const imgUrl = `/images/${encodeURIComponent(item + ".jpg")}`;
        const fallbackUrl = `/images/${encodeURIComponent(item + ".jfif")}`;
        return `
          <div class="image-card">
            <div class="image-card__photo">
              <img src="${imgUrl}" alt="${item}" loading="lazy" onerror="imageFallback(this, '${fallbackUrl}')">
              <div class="image-card__placeholder">
                ${iconSvg}
              </div>
            </div>
            <div class="image-card__body">
              <h4>${item}</h4>
            </div>
          </div>`;
      }).join("")}
    </div>`;
}

// ================================================================
//  HELPER: FORMAT HOTEL DESCRIPTION TO LIST LINES
// ================================================================
function formatDescriptionToLines(desc) {
  if (!desc) return "";
  
  // Split into sentences using a period followed by space
  const sentences = desc.split(/\.\s+/);
  const items = [];
  
  sentences.forEach(sentence => {
    let trimmedSentence = sentence.trim();
    if (!trimmedSentence) return;
    
    // Remove trailing period if it exists
    if (trimmedSentence.endsWith(".")) {
      trimmedSentence = trimmedSentence.slice(0, -1);
    }
    
    // If it starts with "Amenities:" (case-insensitive), strip it
    if (trimmedSentence.toLowerCase().startsWith("amenities:")) {
      trimmedSentence = trimmedSentence.substring(10).trim();
    }
    
    // Now split the sentence by commas
    const commaParts = trimmedSentence.split(",");
    commaParts.forEach(part => {
      let cleaned = part.trim();
      if (!cleaned) return;
      
      // If it starts with "Amenities:" (in case it was after a comma)
      if (cleaned.toLowerCase().startsWith("amenities:")) {
        cleaned = cleaned.substring(10).trim();
      }
      
      if (cleaned) {
        // Capitalize first letter
        cleaned = cleaned.charAt(0).toUpperCase() + cleaned.slice(1);
        items.push(cleaned);
      }
    });
  });
  
  if (items.length === 0) return "";
  
  return `
    <ul class="hotel-details-list">
      ${items.map(item => `<li>${item}</li>`).join("")}
    </ul>`;
}

// ================================================================
//  RENDER PLAN
// ================================================================
function renderPlan(plan) {
  let extractedNotes = "";
  // --- Highlights gallery ---
  const locs = plan.key_locations || [];
  const galleryWrap = $("highlights-wrap");
  if (locs.length) {
    const grid = $("highlights-grid");
    grid.innerHTML = "";
    locs.forEach(loc => {
      const fig = document.createElement("figure");
      fig.className = "highlight-card";
      // Try to load the image; if it 404s, hide the figure
      const img = document.createElement("img");
      img.src = `/images/${encodeURIComponent(loc + ".jpg")}`;
      img.alt = loc;
      img.loading = "lazy";
      img.onerror = () => {
        // Try .jfif
        img.src = `/images/${encodeURIComponent(loc + ".jfif")}`;
        img.onerror = () => fig.remove();
      };
      const cap = document.createElement("figcaption");
      cap.textContent = loc;
      fig.appendChild(img);
      fig.appendChild(cap);
      grid.appendChild(fig);
    });
    galleryWrap.classList.remove("hidden");
  } else {
    galleryWrap.classList.add("hidden");
  }

  // --- Plan sections ---
  const sections = $("plan-sections");
  sections.innerHTML = "";

  const addSection = (label, html) => {
    if (!html) return;
    const div = document.createElement("div");
    div.className = "plan-section scroll-reveal";
    div.innerHTML = `<h2>${label}</h2><div class="content">${html}</div>`;
    sections.appendChild(div);
  };

  // Itinerary (horizontal cards)
  if (plan.itinerary) {
    const { days, practicalNotes } = splitItineraryIntoDays(plan.itinerary);
    extractedNotes = practicalNotes;
    const div = document.createElement("div");
    div.className = "plan-section itinerary-section scroll-reveal";
    
    let html = `<h2>Itinerary</h2>`;
    html += `<div class="itinerary-cards-container"><div class="itinerary-cards-scroll">`;
    
    days.forEach(day => {
      const contentHtml = mdToHtml(day.content);
      const isIntroClass = day.isIntro ? " intro-card" : "";
      html += `
        <div class="day-card${isIntroClass}">
          <div class="day-card__header">
            <h3>${day.title}</h3>
          </div>
          <div class="day-card__body content">
            ${contentHtml}
          </div>
        </div>`;
    });
    
    html += `</div></div>`;
    div.innerHTML = html;
    sections.appendChild(div);
  }

  // Accommodation
  if (plan.accommodation?.length) {
    const tierMap = { Low: "Budget-friendly", Mid: "Mid-range", High: "Premium" };
    const html = `
      <div class="hotels-grid">
        ${plan.accommodation.map(h => {
          const tier = tierMap[h.price_tier] || h.price_tier || "";
          return `
            <div class="hotel-card">
              <div class="hotel-card__header">
                <h3>${h.name}</h3>
                ${tier ? `<span class="badge badge-budget">${tier}</span>` : ""}
              </div>
              ${formatDescriptionToLines(h.description)}
            </div>`;
        }).join("")}
      </div>`;
    addSection("Accommodation", html);
  }

  // Dining
  if (plan.dining?.length) {
    const tierMap = { Low: "Budget-friendly", Mid: "Mid-range", High: "Premium" };
    const html = `
      <div class="restaurants-grid">
        ${plan.dining.map(r => {
          const tier = tierMap[r.price_tier] || r.price_tier || "";
          const cuisine = r.cuisine || "";
          return `
            <div class="restaurant-card">
              <div class="restaurant-card__header">
                <h3>${r.name}</h3>
                ${tier ? `<span class="badge badge-budget">${tier}</span>` : ""}
              </div>
              ${cuisine ? `<p class="restaurant-cuisine"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg> ${cuisine}</p>` : ""}
            </div>`;
        }).join("")}
      </div>`;
    addSection("Dining", html);
  }

  // Key Locations
  // Key Locations
  if (plan.key_locations?.length) {
    const pinSvg = `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,0.2)" stroke-width="1.5"><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg>`;
    addSection("Key Locations", renderImageCards(plan.key_locations, pinSvg));
  }

  // Activities
  if (plan.activities?.length) {
    const activitySvg = `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,0.2)" stroke-width="1.5"><circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/></svg>`;
    addSection("Activities", renderImageCards(plan.activities, activitySvg));
  }

  // Essentials
  if (plan.essentials_checklist?.length) {
    const html = `
      <ul class="pill-list">
        ${plan.essentials_checklist.map(e => `
          <li class="pill-item">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--accent)" stroke-width="3"><polyline points="20 6 9 17 4 12"/></svg>
            <span>${e}</span>
          </li>`).join("")}
      </ul>`;
    addSection("Essentials Checklist", html);
  }

  // Shopping
  if (plan.shopping_tips?.length) {
    const html = `
      <ul class="pill-list">
        ${plan.shopping_tips.map(s => `
          <li class="pill-item">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2H2v10l9.29 9.29c.94.94 2.48.94 3.42 0l4.72-4.72c.94-.94.94-2.48 0-3.42L12 2Z"/><path d="M7 7h.01"/></svg>
            <span>${s}</span>
          </li>`).join("")}
      </ul>`;
    addSection("Shopping Tips", html);
  }

  // Routing
  const routing = plan.routing || {};
  if (routing.available) {
    const wps = (routing.waypoints || []).join(" → ");
    const html = `
      <div class="routing-box">
        ${wps ? `<div><strong>Route:</strong> ${wps}</div>` : ""}
        ${routing.distance_km != null ? `<div><strong>Total distance:</strong> ~${routing.distance_km} km</div>` : ""}
        ${routing.duration_hours != null ? `<div><strong>Driving time:</strong> ~${routing.duration_hours} hours</div>` : ""}
      </div>`;
    addSection("Routing", html);
  } else {
    addSection("Routing", `<p><em>Live routing was not available. The plan above is still complete.</em></p>`);
  }

  // Practical Notes (extracted from itinerary)
  if (extractedNotes) {
    addSection("Practical Notes", mdToHtml(extractedNotes));
  }

  // Run entrance animations
  initScrollAnimations();
}

// ================================================================
//  PLAN BACK BUTTON
// ================================================================
$("plan-back-btn").addEventListener("click", () => {
  showScreen("shortlist");
});

// ================================================================
//  MINIMAL MARKDOWN → HTML
// ================================================================
function mdToHtml(md) {
  if (typeof marked !== "undefined" && marked.parse) {
    return marked.parse(md);
  }
  return md
    // Bold **text**
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    // Italic _text_ or *text*
    .replace(/[_*](.*?)[_*]/g, "<em>$1</em>")
    // Headings # / ## / ###
    .replace(/^####+ (.+)$/gm, "<h4>$1</h4>")
    .replace(/^### (.+)$/gm, "<h3>$1</h3>")
    .replace(/^## (.+)$/gm, "<h3>$1</h3>")
    .replace(/^# (.+)$/gm, "<h3>$1</h3>")
    // Bullet lists
    .replace(/^[-*] (.+)$/gm, "<li>$1</li>")
    .replace(/(<li>.*<\/li>\n?)+/g, m => `<ul>${m}</ul>`)
    // Paragraphs (double newline)
    .split(/\n{2,}/)
    .map(block => block.trim())
    .filter(Boolean)
    .map(block => block.startsWith("<") ? block : `<p>${block.replace(/\n/g, "<br>")}</p>`)
    .join("\n");
}

// ================================================================
//  INIT
// ================================================================
showScreen("hero");
