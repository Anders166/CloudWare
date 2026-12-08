import { useState } from "react";
import { getCatalogImage } from "../../data/catalogVisuals";

export default function CatalogImage({ item, alt, className = "" }) {
  const fallback = getCatalogImage({ ...item, imagen_url: null });
  const [image, setImage] = useState(() => getCatalogImage(item));

  return (
    <img
      className={className}
      src={image}
      alt={alt}
      loading="lazy"
      onError={() => setImage(fallback)}
    />
  );
}
