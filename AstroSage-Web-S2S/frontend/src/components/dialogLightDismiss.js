export function shouldLightDismissDialogClick(dialog, event) {
  if (!dialog || !event || event.target !== dialog) return false;
  const rect = dialog.getBoundingClientRect();
  const isInsideContent =
    rect.top <= event.clientY &&
    event.clientY <= rect.top + rect.height &&
    rect.left <= event.clientX &&
    event.clientX <= rect.left + rect.width;
  return !isInsideContent;
}

export function bindDialogLightDismiss(dialog, onDismiss) {
  if (!dialog || typeof HTMLDialogElement === 'undefined' || 'closedBy' in HTMLDialogElement.prototype) {
    return () => {};
  }
  const onClick = (event) => {
    if (shouldLightDismissDialogClick(dialog, event)) {
      if (onDismiss) onDismiss();
      else dialog.close();
    }
  };
  dialog.addEventListener('click', onClick);
  return () => dialog.removeEventListener('click', onClick);
}
