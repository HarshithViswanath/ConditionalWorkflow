const CDN =
  "https://d2ol7oe51mr4n9.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/";
// To avoid hot-linking, download the four webp files into static/icons/ and change CDN to 'icons/'.
const WORDS = [
  {
    w: "Ask",
    src: CDN + "83de7c35-dd91-4e56-bfb8-0ffafc83d0e0.webp",
    tint: "#E9C22E",
    g: "246 222 104",
    a: "#F2ECDF",
    b: "#F4EBC6",
  },
  {
    w: "Explore",
    src: CDN + "4d952211-0474-48cc-af48-58f68b3b7525.webp",
    tint: "#F2772F",
    g: "249 150 84",
    a: "#F8DCC7",
    b: "#F9CBA9",
  },
  {
    w: "Pay",
    src: CDN + "e2e91fca-5b3f-4e0e-a437-8a581592e407.webp",
    tint: "#3FB874",
    g: "150 206 150",
    a: "#E9EBE0",
    b: "#DFE9D4",
  },
  {
    w: "Plan",
    src: CDN + "6b32bb47-4ad6-4938-a637-c997b373c68b.webp",
    tint: "#C564C4",
    g: "222 150 200",
    a: "#F0E4E6",
    b: "#ECD6E2",
  },
];
const SLOT_MS = 1750,
  LEAVE_MS = 420;
const $ = (s) => document.querySelector(s);
const slot = $("#slot"),
  word = $("#word"),
  icon = $("#icon"),
  bob = icon.parentElement;

// If the icons can't be read cross-origin, the colour mask can't be applied: fall back to the original art.
fetch(WORDS[0].src, { mode: "cors" }).catch(() =>
  document.body.classList.add("notint"),
);

const layers = WORDS.map((d) => {
  const el = document.createElement("div");
  el.className = "layer";
  el.style.cssText = `--g:${d.g};--a:${d.a};--b:${d.b}`;
  $("#layers").appendChild(el);
  return el;
});

let i = -1,
  leaveTimer;
function show(n) {
  i = n;
  const d = WORDS[n];
  layers.forEach((l, k) => l.classList.toggle("on", k === n));
  word.textContent = d.w;
  icon.src = d.src;
  bob.style.setProperty("--tint", d.tint);
  bob.style.setProperty("--src", `url(${d.src})`);
  $("#cta").classList.toggle("flash", n === 3);
  slot.className = "slot";
  void slot.offsetWidth; // restart animation
  slot.classList.add("in");
  clearTimeout(leaveTimer);
  leaveTimer = setTimeout(
    () => slot.classList.replace("in", "out"),
    SLOT_MS - LEAVE_MS,
  );
}

if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
  show(1); // still "Explore" state
  clearTimeout(leaveTimer);
  slot.className = "slot";
} else {
  show(0);
  setInterval(() => {
    if (!document.hidden) show((i + 1) % WORDS.length);
  }, SLOT_MS);
}

/* ---------- programme chips ---------- */
let programme = "BCA";
document.querySelectorAll(".chip").forEach((c) =>
  c.addEventListener("click", () => {
    document.querySelectorAll(".chip").forEach((x) => {
      x.classList.remove("on");
      x.setAttribute("aria-checked", "false");
    });
    c.classList.add("on");
    c.setAttribute("aria-checked", "true");
    programme = c.textContent.trim();
    $("#who").textContent = "Chatting as " + programme;
  }),
);

/* ---------- chat drawer ---------- */
const chat = $("#chat"),
  msgs = $("#msgs"),
  input = $("#input"),
  form = $("#form");
const LABEL = {
  academic: "From the academics handbook",
  fee: "From the fee structure",
  general: "General answer, not from college documents",
};

function setOpen(open) {
  chat.classList.toggle("open", open);
  chat.setAttribute("aria-hidden", String(!open));
  if (open) setTimeout(() => input.focus(), 300);
}
document
  .querySelectorAll("[data-open]")
  .forEach((b) => b.addEventListener("click", () => setOpen(true)));
$("#close").addEventListener("click", () => setOpen(false));
document.addEventListener(
  "keydown",
  (e) => e.key === "Escape" && setOpen(false),
);
document
  .querySelectorAll(".sample")
  .forEach((s) => s.addEventListener("click", () => send(s.textContent)));

function bubble(cls, text, tag) {
  const el = document.createElement("div");
  el.className = "m " + cls;
  if (tag) {
    const t = document.createElement("span");
    t.className = "tag";
    t.textContent = tag;
    el.appendChild(t);
  }
  el.appendChild(document.createTextNode(text.replace(/\*\*/g, "")));
  msgs.appendChild(el);
  msgs.scrollTop = msgs.scrollHeight;
  return el;
}

async function send(text) {
  text = text.trim();
  if (!text) return;
  $("#empty")?.remove();
  bubble("u", text);
  input.value = "";
  const btn = form.querySelector("button");
  btn.disabled = true;
  const wait = bubble("a", "Checking the documents…");
  try {
    const r = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ programme, message: text }),
    });
    const data = await r.json();
    wait.remove();
    if (!r.ok) throw new Error(data.detail || "Request failed");
    bubble("a", data.answer, LABEL[data.route] || LABEL.general);
  } catch (e) {
    wait.remove();
    bubble(
      "a err",
      "I couldn't get an answer. Check that the server is running and GROQ_API_KEY is set.\n" +
        e.message,
    );
  } finally {
    btn.disabled = false;
    input.focus();
  }
}
form.addEventListener("submit", (e) => {
  e.preventDefault();
  send(input.value);
});
