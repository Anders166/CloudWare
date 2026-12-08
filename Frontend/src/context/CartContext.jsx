import { useCallback, useEffect, useMemo, useState } from "react";
import CartContext from "./cartContextInstance";

const CART_STORAGE_KEY = "cloudware-shopping-cart-v1";

function readSavedCart() {
  const saved = localStorage.getItem(CART_STORAGE_KEY);
  if (!saved) return { products: [], services: [] };

  try {
    const parsed = JSON.parse(saved);
    const savedObject = parsed && typeof parsed === "object" ? parsed : null;
    const products = Array.isArray(parsed) ? parsed : savedObject?.products;
    const services = Array.isArray(parsed) ? [] : savedObject?.services;
    if (!Array.isArray(products) || !Array.isArray(services)) {
      localStorage.removeItem(CART_STORAGE_KEY);
      return { products: [], services: [] };
    }
    return {
      products: products.filter((item) => (
      Number.isInteger(item?.product?.id_producto)
      && Number.isFinite(Number(item.product.precio))
      && Number.isInteger(item.quantity)
      && item.quantity > 0
      )),
      services: services.filter((item) => Number.isInteger(item?.service?.id_servicio)),
    };
  } catch (error) {
    if (!(error instanceof SyntaxError)) throw error;
    localStorage.removeItem(CART_STORAGE_KEY);
    return { products: [], services: [] };
  }
}

export function CartProvider({ children }) {
  const [savedCart, setSavedCart] = useState(readSavedCart);
  const { products: items, services: serviceRequests } = savedCart;

  useEffect(() => {
    localStorage.setItem(CART_STORAGE_KEY, JSON.stringify(savedCart));
  }, [savedCart]);

  const addToCart = useCallback((product, quantity = 1) => {
    const available = Number(product.existencias);
    const currentQuantity = items.find((item) => item.product.id_producto === product.id_producto)?.quantity || 0;
    if (!Number.isInteger(quantity) || quantity < 1 || currentQuantity + quantity > available) return false;

    setSavedCart((current) => {
      const existing = current.products.find((item) => item.product.id_producto === product.id_producto);
      if (existing) {
        return {
          ...current,
          products: current.products.map((item) => (
            item.product.id_producto === product.id_producto
              ? { ...item, quantity: item.quantity + quantity }
              : item
          )),
        };
      }
      return { ...current, products: [...current.products, { product, quantity }] };
    });
    return true;
  }, [items]);

  const updateQuantity = useCallback((productId, quantity) => {
    if (!Number.isInteger(quantity) || quantity < 1) return;

    setSavedCart((current) => ({
      ...current,
      products: current.products.map((item) => {
        if (item.product.id_producto !== productId) return item;
        const available = Number(item.product.existencias);
        return {
          ...item,
          quantity: available > 0 ? Math.min(quantity, available) : item.quantity,
        };
      }),
    }));
  }, []);

  const removeFromCart = useCallback((productId) => {
    setSavedCart((current) => ({
      ...current,
      products: current.products.filter((item) => item.product.id_producto !== productId),
    }));
  }, []);

  const refreshProduct = useCallback((product) => {
    setSavedCart((current) => ({
      ...current,
      products: current.products.map((item) => (
        item.product.id_producto === product.id_producto
          ? { ...item, product }
          : item
      )),
    }));
  }, []);

  const addServiceRequest = useCallback((service) => {
    const alreadyAdded = serviceRequests.some((item) => item.service.id_servicio === service.id_servicio);
    if (alreadyAdded) return false;
    setSavedCart((current) => ({
      ...current,
      services: [...current.services, { service }],
    }));
    return true;
  }, [serviceRequests]);

  const removeServiceRequest = useCallback((serviceId) => {
    setSavedCart((current) => ({
      ...current,
      services: current.services.filter((item) => item.service.id_servicio !== serviceId),
    }));
  }, []);

  const clearCart = useCallback(() => {
    localStorage.removeItem(CART_STORAGE_KEY);
    setSavedCart({ products: [], services: [] });
  }, []);

  const refreshService = useCallback((service) => {
    setSavedCart((current) => ({
      ...current,
      services: current.services.map((item) => (
        item.service.id_servicio === service.id_servicio
          ? { ...item, service }
          : item
      )),
    }));
  }, []);

  const cart = useMemo(() => ({
    items,
    serviceRequests,
    itemCount: items.reduce((total, item) => total + item.quantity, 0) + serviceRequests.length,
    totalsByCurrency: [
      ...items.map(({ product, quantity }) => ({
        currency: product.moneda || "COP",
        amount: Number(product.precio) * quantity,
      })),
      ...serviceRequests
        .filter(({ service }) => service.precio_base !== null && service.precio_base !== undefined)
        .map(({ service }) => ({
          currency: service.moneda || "COP",
          amount: Number(service.precio_base),
        })),
    ].reduce((totals, item) => {
      const currency = item.currency;
      totals[currency] = (totals[currency] || 0) + item.amount;
      return totals;
    }, {}),
    quotedServices: serviceRequests.filter(({ service }) => service.precio_base === null || service.precio_base === undefined).length,
    addToCart,
    updateQuantity,
    removeFromCart,
    refreshProduct,
    addServiceRequest,
    removeServiceRequest,
    refreshService,
    clearCart,
  }), [
    addServiceRequest,
    addToCart,
    clearCart,
    items,
    refreshProduct,
    refreshService,
    removeFromCart,
    removeServiceRequest,
    serviceRequests,
    updateQuantity,
  ]);

  return <CartContext.Provider value={cart}>{children}</CartContext.Provider>;
}
