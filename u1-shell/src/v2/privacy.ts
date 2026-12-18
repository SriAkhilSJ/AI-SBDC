// First-run privacy acknowledgment (S16 / FR20). Acknowledgment is explicit:
// closing the notice leaves it unset and any Send reopens it.
export const PRIVACY_ACK_KEY = "sbdc.v2.privacy.ack";

export function isPrivacyAcked(): boolean {
  try {
    return window.localStorage.getItem(PRIVACY_ACK_KEY) === "1";
  } catch {
    return false;
  }
}

export function acknowledgePrivacy(): void {
  try {
    window.localStorage.setItem(PRIVACY_ACK_KEY, "1");
  } catch {
    /* storage unavailable: caller keeps the acknowledgement in component state */
  }
}
