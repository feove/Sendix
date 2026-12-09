/** Browser-side integrity check before any content is uploaded.
 * Does not change or re-encode user files; the backend remains authoritative.
 */
export async function preflightImages(files: File[]): Promise<void> {
  for (const file of files) {
    if (!/\.(jpe?g|png|webp)$/i.test(file.name)) continue;
    // An unsupported or damaged image should fail before any partial package upload.
    try {
      let width = 0, height = 0;
      if ('createImageBitmap' in window) {
        const bitmap = await createImageBitmap(file);
        width = bitmap.width; height = bitmap.height;
        bitmap.close();
      } else {
        const objectUrl = URL.createObjectURL(file);
        try {
          const image = new Image();
          image.src = objectUrl;
          await image.decode();
          width = image.naturalWidth; height = image.naturalHeight;
        } finally { URL.revokeObjectURL(objectUrl); }
      }
      if (width < 1 || height < 1 || width * height > 80_000_000) {
        throw new Error('Unsupported image dimensions');
      }
    } catch {
      throw new Error(`The file "${file.name}" cannot be decoded as an image. Try re-exporting it as JPEG or PNG.`);
    }
  }
}
