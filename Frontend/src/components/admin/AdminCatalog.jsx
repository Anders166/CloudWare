import { useCallback, useEffect, useState } from "react";
import {
  AdminDeleteModal,
  AdminModal,
  AdminNotice,
  AdminPageHeader,
  StatusBadge,
} from "./AdminUi";
import useAuth from "../../context/useAuth";
import {
  createAdminClient,
  createAdminProduct,
  createAdminService,
  deleteAdminClient,
  deleteAdminProduct,
  deleteAdminService,
  fetchAdminClients,
  fetchAdminProducts,
  fetchAdminServices,
  updateAdminClient,
  updateAdminProduct,
  updateAdminService,
} from "../../services/adminService";

const DOCUMENT_OPTIONS = [
  { value: "CC", label: "Cédula de ciudadanía" },
  { value: "CE", label: "Cédula de extranjería" },
  { value: "TI", label: "Tarjeta de identidad" },
  { value: "PASAPORTE", label: "Pasaporte" },
  { value: "NIT", label: "NIT" },
];

const STATUS_OPTIONS = [
  { value: "activo", label: "Activo" },
  { value: "inactivo", label: "Inactivo" },
];

const CUSTOMER_TYPE_OPTIONS = [
  { value: "persona", label: "Persona natural" },
  { value: "empresa", label: "Empresa" },
];

const CONFIG = {
  services: {
    title: "Servicios",
    eyebrow: "Catálogo comercial",
    description: "Administra los servicios de desarrollo y sus precios de referencia.",
    endpoint: "services",
    idField: "id_servicio",
    fetch: fetchAdminServices,
    create: createAdminService,
    update: updateAdminService,
    remove: deleteAdminService,
    columns: [
      { key: "codigo", label: "Código" },
      { key: "nombre", label: "Servicio" },
      { key: "categoria", label: "Categoría" },
      { key: "precio_base", label: "Precio base", format: formatPrice },
      { key: "estado", label: "Estado", format: (record) => <StatusBadge status={record.estado} /> },
    ],
    fields: [
      { key: "codigo", label: "Código", required: true, maxLength: 40 },
      { key: "nombre", label: "Nombre", required: true, minLength: 2, maxLength: 120 },
      { key: "categoria", label: "Categoría", required: true, minLength: 2, maxLength: 80, defaultValue: "Servicios digitales" },
      { key: "descripcion", label: "Descripción", type: "textarea", maxLength: 5000, wide: true },
      { key: "caracteristicas", label: "Características (una por línea)", type: "textarea", maxLength: 5000, wide: true },
      { key: "condiciones", label: "Condiciones de prestación", type: "textarea", maxLength: 5000, wide: true },
      { key: "imagen_url", label: "URL de imagen HTTPS", type: "url", maxLength: 1000, wide: true, help: "Opcional. Si queda vacío se muestra una imagen ilustrativa del catálogo." },
      { key: "precio_base", label: "Precio base", type: "number", min: 0, step: "0.01", emptyAsNull: true, required: false, help: "Déjalo vacío si se cotiza a medida." },
      { key: "moneda", label: "Moneda (ISO)", required: true, minLength: 3, maxLength: 3, defaultValue: "COP" },
      { key: "estado", label: "Estado", type: "select", options: STATUS_OPTIONS, defaultValue: "activo", required: true },
    ],
    initial: { categoria: "Servicios digitales", precio_base: null, moneda: "COP", estado: "activo" },
  },
  products: {
    title: "Productos",
    eyebrow: "Catálogo comercial",
    description: "Administra productos, precios y existencias disponibles.",
    endpoint: "products",
    idField: "id_producto",
    fetch: fetchAdminProducts,
    create: createAdminProduct,
    update: updateAdminProduct,
    remove: deleteAdminProduct,
    columns: [
      { key: "codigo", label: "Código" },
      { key: "nombre", label: "Producto" },
      { key: "categoria", label: "Categoría" },
      { key: "precio", label: "Precio", format: formatPrice },
      { key: "existencias", label: "Existencias" },
      { key: "estado", label: "Estado", format: (record) => <StatusBadge status={record.estado} /> },
    ],
    fields: [
      { key: "codigo", label: "Código", required: true, maxLength: 40 },
      { key: "nombre", label: "Nombre", required: true, minLength: 2, maxLength: 120 },
      { key: "categoria", label: "Categoría", required: true, minLength: 2, maxLength: 80, defaultValue: "Software" },
      { key: "descripcion", label: "Descripción", type: "textarea", maxLength: 5000, wide: true },
      { key: "caracteristicas", label: "Características técnicas (una por línea)", type: "textarea", maxLength: 5000, wide: true },
      { key: "imagen_url", label: "URL de imagen HTTPS", type: "url", maxLength: 1000, wide: true, help: "Opcional. Si queda vacío se muestra una imagen ilustrativa del catálogo." },
      { key: "precio", label: "Precio", type: "number", min: 0, step: "0.01", required: true },
      { key: "moneda", label: "Moneda (ISO)", required: true, minLength: 3, maxLength: 3, defaultValue: "COP" },
      { key: "existencias", label: "Existencias", type: "number", min: 0, step: 1, required: true },
      { key: "estado", label: "Estado", type: "select", options: STATUS_OPTIONS, defaultValue: "activo", required: true },
    ],
    initial: { categoria: "Software", precio: "", moneda: "COP", existencias: 0, estado: "activo" },
  },
  clients: {
    title: "Clientes",
    eyebrow: "Gestión de clientes",
    description: "Administra las cuentas de cliente, sus datos comerciales y su estado.",
    endpoint: "clients",
    idField: "id_cliente",
    fetch: fetchAdminClients,
    create: createAdminClient,
    update: updateAdminClient,
    remove: deleteAdminClient,
    columns: [
      { key: "nombres", label: "Cliente", format: (record) => <div><p className="font-semibold text-brand-950">{record.nombres} {record.apellidos}</p><p className="mt-1 text-slate-500">{record.email}</p></div> },
      { key: "numero_documento", label: "Documento", format: (record) => `${record.tipo_documento} · ${record.numero_documento}` },
      { key: "razon_social", label: "Tipo / razón social", format: (record) => <div><p className="capitalize">{record.tipo_cliente}</p><p className="mt-1 text-slate-500">{record.razon_social || "—"}</p></div> },
      { key: "estado", label: "Estado", format: (record) => <StatusBadge status={record.estado} /> },
    ],
    createFields: [
      { key: "nombres", label: "Nombres", required: true, minLength: 2, maxLength: 100 },
      { key: "apellidos", label: "Apellidos", required: true, minLength: 2, maxLength: 100 },
      { key: "tipo_documento", label: "Tipo de documento", type: "select", options: DOCUMENT_OPTIONS, required: true },
      { key: "numero_documento", label: "Número de documento", required: true, minLength: 5, maxLength: 30 },
      { key: "direccion", label: "Dirección", required: true, maxLength: 200, wide: true },
      { key: "telefono", label: "Teléfono", type: "tel", required: true, maxLength: 30 },
      { key: "email", label: "Correo", type: "email", required: true, maxLength: 150 },
      { key: "password", label: "Contraseña temporal", type: "password", required: true, minLength: 10, maxLength: 72, help: "Mínimo 10 caracteres; combina mayúsculas, minúsculas, números y símbolos. No uses el nombre del cliente." },
      { key: "tipo_cliente", label: "Tipo de cliente", type: "select", options: CUSTOMER_TYPE_OPTIONS, defaultValue: "persona", required: true },
      { key: "razon_social", label: "Razón social", maxLength: 150, requiredWhenCompany: true },
      { key: "observaciones", label: "Observaciones", type: "textarea", maxLength: 500, wide: true },
      { key: "acepta_tratamiento_datos", label: "El cliente acepta la política de tratamiento de datos.", type: "checkbox", required: true, wide: true },
    ],
    editFields: [
      { key: "tipo_cliente", label: "Tipo de cliente", type: "select", options: CUSTOMER_TYPE_OPTIONS, required: true },
      { key: "razon_social", label: "Razón social", maxLength: 150, requiredWhenCompany: true },
      { key: "observaciones", label: "Observaciones", type: "textarea", maxLength: 500, wide: true },
      { key: "estado", label: "Estado", type: "select", options: STATUS_OPTIONS, required: true },
    ],
    initial: { tipo_cliente: "persona", estado: "activo", acepta_tratamiento_datos: false },
  },
};

function formatPrice(record, key) {
  const price = record[key];
  if (price === null || price === undefined || price === "") return "Cotizar";
  const formattedAmount = new Intl.NumberFormat("es-CO", {
    maximumFractionDigits: 2,
  }).format(Number(price));
  return `${record.moneda || "COP"} ${formattedAmount}`;
}

function getInitialValues(fields, record, initial = {}) {
  return fields.reduce((values, field) => {
    const value = record?.[field.key];
    values[field.key] = value ?? initial[field.key] ?? field.defaultValue ?? (field.type === "checkbox" ? false : "");
    return values;
  }, {});
}

function CatalogForm({ title, fields, record, initial, saving, onSubmit, onCancel }) {
  const [values, setValues] = useState(() => getInitialValues(fields, record, initial));
  const [error, setError] = useState("");

  const handleChange = (event) => {
    const { checked, name, type, value } = event.target;
    setValues((current) => ({ ...current, [name]: type === "checkbox" ? checked : value }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    const payload = { ...values };
    for (const field of fields) {
      if (field.type === "number") {
        payload[field.key] = payload[field.key] === "" && field.emptyAsNull
          ? null
          : Number(payload[field.key]);
      }
    }

    try {
      await onSubmit(payload);
    } catch (submitError) {
      setError(submitError.message);
    }
  };

  return (
    <form className="space-y-5" onSubmit={handleSubmit}>
      <AdminNotice notice={error ? { type: "error", message: error } : null} />
      <div className="grid gap-4 sm:grid-cols-2">
        {fields.map((field) => {
          const fieldId = `${field.key}-${record?.id_cliente || record?.id_producto || record?.id_servicio || "new"}`;
          const required = field.required || (field.requiredWhenCompany && values.tipo_cliente === "empresa");
          const wrapperClass = field.wide ? "sm:col-span-2" : "";
          const commonProps = {
            id: fieldId,
            name: field.key,
            required: Boolean(required),
            maxLength: field.maxLength,
            minLength: field.minLength,
            min: field.min,
            step: field.step,
            value: values[field.key] ?? "",
            onChange: handleChange,
            className: "mt-1 w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm text-slate-800 outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100",
          };

          if (field.type === "checkbox") {
            return (
              <label key={field.key} htmlFor={fieldId} className={`flex items-start gap-3 text-sm text-slate-700 ${wrapperClass}`}>
                <input
                  id={fieldId}
                  name={field.key}
                  type="checkbox"
                  required={Boolean(required)}
                  checked={Boolean(values[field.key])}
                  onChange={handleChange}
                  className="mt-1 h-4 w-4 rounded border-slate-300 text-brand-700 focus:ring-brand-600"
                />
                <span>{field.label}</span>
              </label>
            );
          }

          return (
            <label key={field.key} htmlFor={fieldId} className={`block text-sm font-semibold text-slate-700 ${wrapperClass}`}>
              {field.label}
              {field.type === "textarea" ? (
                <textarea {...commonProps} rows={3} />
              ) : field.type === "select" ? (
                <select {...commonProps}>
                  <option value="">Selecciona una opción</option>
                  {field.options.map((option) => (
                    <option key={option.value} value={option.value}>{option.label}</option>
                  ))}
                </select>
              ) : (
                <input
                  {...commonProps}
                  type={field.type || "text"}
                  autoComplete={field.type === "password" ? "new-password" : undefined}
                />
              )}
              {field.help && <span className="mt-1 block text-xs font-normal text-slate-500">{field.help}</span>}
            </label>
          );
        })}
      </div>
      <div className="flex flex-col-reverse gap-3 border-t border-slate-100 pt-4 sm:flex-row sm:justify-end">
        <button type="button" onClick={onCancel} className="rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50">
          Cancelar
        </button>
        <button type="submit" disabled={saving} className="rounded-xl bg-brand-700 px-5 py-2.5 text-sm font-bold text-white hover:bg-brand-900 disabled:cursor-not-allowed disabled:opacity-60">
          {saving ? "Guardando..." : title}
        </button>
      </div>
    </form>
  );
}

export default function AdminCatalog({ resource }) {
  const config = CONFIG[resource];
  const { auth } = useAuth();
  const permissions = auth.user.permisos || [];
  const canCreate = permissions.includes(`${config.endpoint}:create`);
  const canUpdate = permissions.includes(`${config.endpoint}:update`);
  const canDelete = permissions.includes(`${config.endpoint}:delete`);
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [loadError, setLoadError] = useState("");
  const [notice, setNotice] = useState(null);
  const [modalRecord, setModalRecord] = useState(undefined);
  const [recordToDelete, setRecordToDelete] = useState(null);
  const fields = modalRecord ? (config.editFields || config.fields) : (config.createFields || config.fields);

  const refresh = useCallback(async () => {
    try {
      setRecords(await config.fetch(auth.token));
      setLoadError("");
    } catch (error) {
      setLoadError(error.message);
    } finally {
      setLoading(false);
    }
  }, [auth.token, config]);

  useEffect(() => {
    let active = true;
    config.fetch(auth.token)
      .then((result) => {
        if (active) {
          setRecords(result);
          setLoadError("");
        }
      })
      .catch((error) => {
        if (active) setLoadError(error.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [auth.token, config]);

  const saveRecord = async (payload) => {
    setSaving(true);
    setNotice(null);
    try {
      if (modalRecord) {
        await config.update(auth.token, modalRecord[config.idField], payload);
        setNotice({ type: "success", message: `${config.title.slice(0, -1)} actualizado correctamente.` });
      } else {
        await config.create(auth.token, payload);
        setNotice({ type: "success", message: `${config.title.slice(0, -1)} creado correctamente.` });
      }
      setModalRecord(undefined);
      await refresh();
    } catch (error) {
      setNotice({ type: "error", message: error.message });
      throw error;
    } finally {
      setSaving(false);
    }
  };

  const removeRecord = async () => {
    if (!recordToDelete) return;
    const record = recordToDelete;
    const recordId = record[config.idField];
    setRecordToDelete(null);
    setDeletingId(recordId);
    setNotice(null);
    try {
      const result = await config.remove(auth.token, recordId);
      setNotice({ type: "success", message: result.message });
      await refresh();
    } catch (error) {
      setNotice({ type: "error", message: error.message });
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <>
      <AdminPageHeader
        eyebrow={config.eyebrow}
        title={config.title}
        description={config.description}
        action={canCreate && (
          <button type="button" onClick={() => setModalRecord(null)} className="rounded-xl bg-brand-700 px-4 py-3 text-sm font-bold text-white shadow-sm hover:bg-brand-900">
            Crear {resource === "clients" ? "cliente" : resource === "services" ? "servicio" : "producto"}
          </button>
        )}
      />
      <div className="space-y-4">
        <AdminNotice notice={notice} />
        <AdminNotice notice={loadError ? { type: "error", message: loadError } : null} />
        <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
          {loading ? (
            <p className="p-6 text-sm text-slate-600" role="status">Cargando {config.title.toLocaleLowerCase()}...</p>
          ) : loadError ? (
            <p className="p-6 text-sm text-slate-600">No se pudo cargar la lista.</p>
          ) : records.length === 0 ? (
            <p className="p-6 text-sm text-slate-600">No hay {config.title.toLocaleLowerCase()} registrados.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                  <tr>
                    {config.columns.map((column) => <th key={column.key} scope="col" className="px-5 py-4 font-semibold">{column.label}</th>)}
                    {(canUpdate || canDelete) && <th scope="col" className="px-5 py-4 text-right font-semibold">Acciones</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {records.map((record) => (
                    <tr key={record[config.idField]} className="align-top">
                      {config.columns.map((column) => (
                        <td key={column.key} className="px-5 py-4 text-slate-700">
                          {column.format
                            ? column.format(record, column.key)
                            : record[column.key] ?? "—"}
                        </td>
                      ))}
                      {(canUpdate || canDelete) && (
                        <td className="px-5 py-4">
                          <div className="flex justify-end gap-2">
                            {canUpdate && (
                              <button type="button" onClick={() => setModalRecord(record)} className="rounded-lg border border-slate-300 px-3 py-2 text-xs font-bold text-slate-700 hover:bg-slate-50">
                                Editar
                              </button>
                            )}
                            {canDelete && (
                              <button
                                type="button"
                                disabled={deletingId === record[config.idField]}
                                onClick={() => setRecordToDelete(record)}
                                className="rounded-lg border border-red-200 px-3 py-2 text-xs font-bold text-red-700 hover:bg-red-50 disabled:opacity-50"
                              >
                                {deletingId === record[config.idField] ? "Eliminando..." : "Eliminar"}
                              </button>
                            )}
                          </div>
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
      {modalRecord !== undefined && (
        <AdminModal title={`${modalRecord ? "Editar" : "Crear"} ${config.title.slice(0, -1).toLocaleLowerCase()}`} onClose={() => setModalRecord(undefined)}>
          <CatalogForm
            key={`${resource}-${modalRecord?.[config.idField] || "new"}`}
            title={modalRecord ? "Guardar cambios" : "Crear registro"}
            fields={fields}
            record={modalRecord || null}
            initial={config.initial}
            saving={saving}
            onSubmit={saveRecord}
            onCancel={() => setModalRecord(undefined)}
          />
        </AdminModal>
      )}
      {recordToDelete && (
        <AdminDeleteModal
          itemName={recordToDelete.nombre || `${recordToDelete.nombres} ${recordToDelete.apellidos}`}
          description={resource === "clients"
            ? "También se eliminarán su cuenta de acceso y la aceptación de tratamiento de datos. Esta acción no se puede deshacer."
            : undefined}
          onClose={() => setRecordToDelete(null)}
          onConfirm={removeRecord}
        />
      )}
    </>
  );
}
