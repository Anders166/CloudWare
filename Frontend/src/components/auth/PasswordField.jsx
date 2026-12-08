import { useState } from "react";
import FormField from "./FormField";

const PasswordField = (props) => {
  const [visible, setVisible] = useState(false);

  return (
    <FormField
      {...props}
      type={visible ? "text" : "password"}
      trailing={(
        <button
          type="button"
          className="rounded px-1 text-xs font-semibold text-brand-700 hover:text-brand-950"
          aria-label={visible ? "Ocultar contraseña" : "Mostrar contraseña"}
          aria-pressed={visible}
          onClick={() => setVisible((current) => !current)}
        >
          {visible ? "Ocultar" : "Mostrar"}
        </button>
      )}
    />
  );
};

export default PasswordField;
