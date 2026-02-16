export function getOrCreateSessionId() {
  const key = "marketiq_session_id";
  const existing = window.sessionStorage.getItem(key);
  if (existing) return existing;

  const id = `sess_${Math.random().toString(16).slice(2)}_${Date.now()}`;
  window.sessionStorage.setItem(key, id);
  return id;
}
