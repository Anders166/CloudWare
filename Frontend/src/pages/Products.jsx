import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import ProductCard from "../components/catalog/ProductCard";
import useCart from "../context/useCart";
import { fetchProducts } from "../services/catalogService";

export default function Products() {
  const [products, setProducts] = useState([]);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("Todas");
  const [availability, setAvailability] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const { addToCart } = useCart();

  useEffect(() => {
    let active = true;
    fetchProducts()
      .then((result) => {
        if (active) setProducts(result);
      })
      .catch((requestError) => {
        if (active) setError(requestError.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const categories = useMemo(
    () => [...new Set(products.map((product) => product.categoria).filter(Boolean))]
      .sort((left, right) => left.localeCompare(right, "es")),
    [products],
  );

  const filteredProducts = useMemo(() => {
    const normalizedSearch = search.trim().toLocaleLowerCase("es");
    return products.filter((product) => {
      const matchesSearch = [
        product.nombre,
        product.codigo,
        product.descripcion,
        product.categoria,
        product.caracteristicas,
      ].some((value) => value?.toLocaleLowerCase("es").includes(normalizedSearch));
      const matchesCategory = category === "Todas" || product.categoria === category;
      const matchesAvailability = availability === "all"
        || (availability === "available" && Number(product.existencias) > 0)
        || (availability === "unavailable" && Number(product.existencias) === 0);
      return matchesSearch && matchesCategory && matchesAvailability;
    });
  }, [availability, category, products, search]);

  const handleAdd = (product) => {
    const added = addToCart(product);
    setNotice(added
      ? { type: "success", message: `${product.nombre} se agregó al carrito.` }
      : { type: "error", message: `No hay existencias suficientes de ${product.nombre}.` });
  };

  return (
    <main>
      <section className="bg-brand-950">
        <div className="mx-auto max-w-7xl px-5 py-16 sm:px-8 sm:py-20 lg:px-10">
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-mint-400">Catálogo CloudWare</p>
          <h1 className="mt-4 text-4xl font-bold tracking-tight text-white sm:text-5xl">Productos digitales para crecer.</h1>
          <p className="mt-5 max-w-2xl text-lg leading-8 text-slate-300">
            Explora las soluciones disponibles, compara sus características y agrega al carrito lo que necesitas.
          </p>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-5 py-12 sm:px-8 lg:px-10 lg:py-16">
        <div className="flex flex-col gap-6 border-b border-slate-200 pb-7 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p className="text-sm font-bold uppercase tracking-[0.18em] text-brand-700">Encuentra tu solución</p>
            <h2 className="mt-2 text-2xl font-bold text-brand-950">Catálogo de productos</h2>
          </div>
          <div className="grid gap-3 sm:grid-cols-3 lg:w-[min(100%,48rem)]">
            <label className="text-sm font-semibold text-slate-700 sm:col-span-3 lg:col-span-1">
              Buscar
              <input
                className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 font-normal outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
                type="search"
                placeholder="Nombre, código o característica"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
            </label>
            <label className="text-sm font-semibold text-slate-700">
              Categoría
              <select
                className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 font-normal outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
                value={category}
                onChange={(event) => setCategory(event.target.value)}
              >
                <option value="Todas">Todas las categorías</option>
                {categories.map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
            </label>
            <label className="text-sm font-semibold text-slate-700">
              Disponibilidad
              <select
                className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 font-normal outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
                value={availability}
                onChange={(event) => setAvailability(event.target.value)}
              >
                <option value="all">Todas</option>
                <option value="available">Disponibles</option>
                <option value="unavailable">Agotados</option>
              </select>
            </label>
          </div>
        </div>

        {notice && <p className={`mt-5 rounded-xl px-4 py-3 text-sm font-semibold ${notice.type === "error" ? "bg-red-50 text-red-800" : "bg-emerald-50 text-emerald-800"}`} role={notice.type === "error" ? "alert" : "status"}>{notice.message}</p>}
        {error && <p className="mt-6 rounded-xl bg-red-50 px-4 py-3 text-sm text-red-800" role="alert">{error}</p>}
        {loading && <p className="py-12 text-center text-slate-600" role="status">Cargando productos...</p>}
        {!loading && !error && products.length === 0 && (
          <div className="mt-10 rounded-3xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center">
            <h3 className="text-xl font-bold text-brand-950">Estamos preparando el catálogo</h3>
            <p className="mx-auto mt-2 max-w-lg text-slate-600">Por ahora no hay productos publicados. Escríbenos y te ayudaremos a encontrar una solución.</p>
            <Link className="mt-6 inline-flex rounded-full bg-brand-700 px-5 py-3 text-sm font-bold text-white hover:bg-brand-900" to="/contacto">Contactar a CloudWare</Link>
          </div>
        )}
        {!loading && !error && products.length > 0 && filteredProducts.length === 0 && (
          <p className="py-12 text-center text-slate-600">No encontramos productos con esos filtros. Prueba otra búsqueda o categoría.</p>
        )}
        {!loading && !error && filteredProducts.length > 0 && (
          <div className="mt-8 grid gap-6 sm:grid-cols-2 xl:grid-cols-3">
            {filteredProducts.map((product) => (
              <ProductCard key={product.id_producto} product={product} onAdd={handleAdd} />
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
