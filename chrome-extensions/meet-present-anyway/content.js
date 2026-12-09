// Meet covers its own view with "You are presenting" whenever you share
// a whole screen or window, and the others see your screen either way.
// Click "Show my screen anyway" as soon as it appears.
const LABEL = "show my screen anyway";
let pending = false;

function dismiss() {
  pending = false;
  for (const el of document.querySelectorAll('button, [role="button"]')) {
    if (el.textContent.trim().toLowerCase() === LABEL) el.click();
  }
}

new MutationObserver(() => {
  if (pending) return;
  pending = true;
  setTimeout(dismiss, 250);
}).observe(document.body, { childList: true, subtree: true });
