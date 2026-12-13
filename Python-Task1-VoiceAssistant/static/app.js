const $ = (id) => document.getElementById(id);
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognition = null, listening = false, speaking = false, busy = false;
let pending = null, history = [], reminders = load();

function load() {
  try {
    const saved = JSON.parse(localStorage.getItem("reminders"));
    return Array.isArray(saved) ? saved : [];
  } catch { return []; }
}
function save() {
  try { localStorage.setItem("reminders", JSON.stringify(reminders)); } catch {}
}
function add(text, who, url) {
  const el = document.createElement("div");
  el.className = "msg " + who;
  el.textContent = text;
  if (url) {
    const link = document.createElement("a");
    link.href = url; link.target = "_blank"; link.rel = "noopener noreferrer";
    link.textContent = " Open link";
    el.append(link);
  }
  $("chat").append(el);
  $("chat").scrollTop = $("chat").scrollHeight;
}
function status(text) { $("status").textContent = text; }

// The mic is paused while Nova talks so it never hears itself.
function speak(text) {
  if ($("mute").checked || !window.speechSynthesis) return resume();
  speaking = true;
  if (listening) recognition.abort();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "en-IN";
  utterance.onend = utterance.onerror = () => {
    speaking = speechSynthesis.pending || speechSynthesis.speaking;
    resume();
  };
  speechSynthesis.speak(utterance);
}
function resume() {
  if ($("handsfree").checked && !speaking && !listening) setTimeout(start, 300);
}
function start() {
  if (!recognition || listening || speaking) return;
  try { recognition.start(); } catch {}
}

async function ask(text) {
  if (busy) return;
  busy = true;
  add(text, "user");
  status("Thinking… (a sleeping free server can take a minute)");
  try {
    const response = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text, pending, history, passcode: $("passcode").value,
        google_token: pending && googleValid() ? googleToken : "",
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      }),
    });
    const data = await response.json();
    const action = data.action;
    pending = ["confirm_email", "email_draft"].includes(action?.type) ? action.email : null;
    history = [...history, { role: "user", content: text },
               { role: "assistant", content: data.reply }].slice(-6);
    add(data.reply, "nova", action?.type === "open_url" ? action.url : null);
    if (action?.type === "open_url") window.open(action.url, "_blank", "noopener");
    if (action?.type === "reminder") {
      reminders.push({ at: Date.now() + action.seconds * 1000, message: action.message });
      save();
    }
    if (action?.type === "cancel_reminders") { reminders = []; save(); }
    speak(data.reply);
  } catch {
    add("I couldn't reach the server.", "nova");
    speak("I couldn't reach the server.");
  } finally {
    busy = false;
    status("Tap the mic or type");
  }
}

setInterval(() => {
  const due = reminders.filter((r) => r.at <= Date.now());
  if (!due.length) return;
  reminders = reminders.filter((r) => r.at > Date.now());
  save();
  due.forEach((r) => { add("⏰ Reminder: " + r.message, "nova"); speak("Reminder: " + r.message); });
}, 1000);

if (Recognition) {
  recognition = new Recognition();
  recognition.lang = "en-IN";
  recognition.onstart = () => { listening = true; $("mic").classList.add("on"); status("Listening…"); };
  recognition.onend = () => {
    listening = false;
    $("mic").classList.remove("on");
    if (!busy) { status("Tap the mic or type"); resume(); }
  };
  recognition.onresult = (event) => {
    let text = event.results[0][0].transcript.trim();
    if ($("handsfree").checked && !pending) {
      const wake = text.match(/^(?:(?:hey|ok|okay)\s+)?nova\b[,\s]*/i);
      if (!wake) return;
      text = text.slice(wake[0].length) || "hello";
    }
    ask(text);
  };
  recognition.onerror = (event) => {
    if (["not-allowed", "service-not-allowed", "audio-capture", "network"].includes(event.error)) {
      $("handsfree").checked = false;
      add("Microphone or speech service unavailable (" + event.error + "). You can type.", "nova");
    }
  };
  $("mic").onclick = () => {
    window.speechSynthesis?.cancel();
    speaking = false;
    listening ? recognition.stop() : start();
  };
  $("handsfree").onchange = () => ($("handsfree").checked ? start() : recognition.abort());
} else {
  $("mic").disabled = $("handsfree").disabled = true;
  add("This browser has no speech recognition. Try Chrome or Edge, or type below.", "nova");
}

$("form").onsubmit = (event) => {
  event.preventDefault();
  const text = $("text").value.trim();
  if (text && !busy) { $("text").value = ""; ask(text); }
};

// ---- Google sign-in: a short-lived token kept only in memory, never saved ----
const GMAIL_SCOPE = "https://www.googleapis.com/auth/gmail.send";
const SCOPES = GMAIL_SCOPE + " https://www.googleapis.com/auth/userinfo.email";
let googleToken = "", googleExpiry = 0, tokenClient = null;

function googleValid() { return googleToken && Date.now() < googleExpiry; }

function googleStatus() {
  $("google-status").textContent = googleValid()
    ? "Signed in as " + (googleStatus.email || "your Google account") + " (tap to sign out)"
    : "";
  $("google-signin").textContent = googleValid()
    ? "Sign out of Google" : "Sign in with Google to send email";
}

function googleSignOut() {
  try { if (googleToken) google.accounts.oauth2.revoke(googleToken, () => {}); } catch {}
  googleToken = ""; googleExpiry = 0; googleStatus.email = "";
  googleStatus();
}

async function googleReady(clientId) {
  tokenClient = google.accounts.oauth2.initTokenClient({
    client_id: clientId,
    scope: SCOPES,
    callback: async (response) => {
      if (response.error) {
        add("Google sign-in did not finish (" + response.error + ").", "nova");
        return;
      }
      if (!google.accounts.oauth2.hasGrantedAllScopes(response, GMAIL_SCOPE)) {
        add("Please tick the permission to send email, then sign in again.", "nova");
        return;
      }
      googleToken = response.access_token;
      googleExpiry = Date.now() + (Number(response.expires_in) - 60) * 1000;
      try {
        const info = await fetch("https://www.googleapis.com/oauth2/v3/userinfo",
          { headers: { Authorization: "Bearer " + googleToken } });
        googleStatus.email = (await info.json()).email || "";
      } catch {}
      googleStatus();
      add("Signed in. Say: email NAME at example dot com saying hello.", "nova");
    },
  });
  $("google-signin").onclick = () =>
    googleValid() ? googleSignOut() : tokenClient.requestAccessToken();
  setInterval(googleStatus, 30000);
}

(async function initGoogle() {
  let clientId = "";
  try { clientId = (await (await fetch("/api/config")).json()).google_client_id; } catch {}
  if (!clientId) return;
  $("google-box").hidden = false;
  const wait = () => (window.google?.accounts?.oauth2 ? googleReady(clientId) : setTimeout(wait, 300));
  wait();
})();
