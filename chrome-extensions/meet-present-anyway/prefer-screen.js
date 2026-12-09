// Runs in the page itself (world MAIN) so it can wrap Meet's call. Asks
// Chrome to open its share dialog on "Entire Screen" instead of "Chrome
// Tab"; on Hyprland the share picker then answers with the left monitor.
const original = MediaDevices.prototype.getDisplayMedia;
MediaDevices.prototype.getDisplayMedia = function (options = {}) {
  let video = options.video;
  if (video === undefined || video === true) video = {};
  if (video && typeof video === "object") video = { ...video, displaySurface: "monitor" };
  return original.call(this, { ...options, video, monitorTypeSurfaces: "include" });
};
