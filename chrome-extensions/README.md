# Chrome extensions

Small unpacked extensions. Chrome no longer honours `--load-extension`, so
load each one by hand once per profile: `chrome://extensions`, turn on
Developer mode, then Load unpacked and pick the folder. Chrome keeps it
loaded from here, so a `git pull` updates it (press the reload arrow on
its card).

- `meet-present-anyway`: clicks Google Meet's "Show my screen anyway" when
  you present a whole screen or window.
