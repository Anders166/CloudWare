const availableSections = [
  "dashboard:read",
  "users:read",
  "clients:read",
  "services:read",
  "products:read",
  "orders:read",
  "reports:read",
  "roles:read",
];

export function hasPanelAccess(user) {
  return user?.rol?.toLocaleLowerCase() === "cliente"
    || user?.permisos?.some((permission) => availableSections.includes(permission));
}
