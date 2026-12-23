// Cloudinary can resize and compress images as they are served. Adding "w_600,q_auto,f_auto" to the
// address gives smaller files and a faster shop. Any other address is returned unchanged.
export function imageUrl(url, width = 600) {
  if (!url || !url.includes('res.cloudinary.com') || !url.includes('/upload/')) return url
  return url.replace('/upload/', `/upload/w_${width},c_limit,q_auto,f_auto/`)
}
