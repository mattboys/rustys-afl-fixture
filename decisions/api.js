import { project, publishableKey } from "./config.js";

export const configured =
  /^https:\/\/[a-z0-9-]+\.supabase\.co$/.test(project) &&
  publishableKey.startsWith("sb_publishable_");
const storageKey = "fixture-lab-session";
const fragment = new URLSearchParams(location.hash.slice(1));
export const linkError = fragment.has("error") || fragment.has("error_code");
if (fragment.has("access_token") || linkError) {
  history.replaceState(null, "", location.pathname + location.search);
  if (fragment.has("access_token"))
    sessionStorage.setItem(storageKey, fragment.get("access_token"));
}
export function signedIn() {
  return Boolean(sessionStorage.getItem(storageKey));
}
export function signOut() {
  sessionStorage.removeItem(storageKey);
}

async function request(path, data, privateCall = true) {
  if (!configured) throw new Error("Sign-in needs setup.");
  const headers = {
    apikey: publishableKey,
    "Content-Type": "application/json",
  };
  if (privateCall)
    headers.Authorization = "Bearer " + sessionStorage.getItem(storageKey);
  const result = await fetch(project + path, {
    method: "POST",
    headers,
    body: JSON.stringify(data),
    signal: AbortSignal.timeout(15000),
  });
  if (!result.ok) {
    if (privateCall && [401, 403].includes(result.status)) {
      signOut();
      throw new Error("Please sign in again with Matt’s or Rusty’s email.");
    }
    if (result.status === 429)
      throw new Error("Too many requests. Wait a minute before trying again.");
    if (!privateCall)
      throw new Error(
        "Email could not be sent. Check the address or ask Matt to check email setup.",
      );
    throw new Error(
      "Couldn’t sync. Refresh to check the latest decision before retrying.",
    );
  }
  const text = await result.text();
  return text ? JSON.parse(text) : null;
}

export const board = () => request("/rest/v1/rpc/fixture_board", {});
export const post = (topic, action, body, revision) =>
  request("/rest/v1/rpc/fixture_post", {
    p_topic: topic,
    p_action: action,
    p_body: body,
    p_revision: revision,
  });

export async function sendLink(url, address) {
  const email =
    address || (await request("/rest/v1/rpc/fixture_recipient", {}));
  if (!email) throw new Error("Rusty’s account needs setup.");
  await request(
    "/auth/v1/otp?redirect_to=" + encodeURIComponent(url),
    { email, create_user: false },
    false,
  );
}
