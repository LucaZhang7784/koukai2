/** Small artwork beside names in compact UI lists. */
export function listThumb(url: string | null | undefined): HTMLImageElement | null {
  if (!url) return null;
  const img = document.createElement("img");
  img.className = "uw2-list-thumb";
  img.src = url;
  img.alt = "";
  img.loading = "lazy";
  img.onerror = () => { img.remove(); };
  return img;
}

export const goodThumbUrl = (id: number): string =>
  `/assets/art/goods/good_${String(id).padStart(2, "0")}.png`;

export const cannonThumbUrl = (id: number): string | null =>
  id >= 1 ? `/assets/art/cannons/cannon_${String(id).padStart(2, "0")}.png` : null;
