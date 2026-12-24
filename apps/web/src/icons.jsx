export function Icon({ name, size = 18 }) {
  const common = {
    width: size,
    height: size,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: "1.6",
    strokeLinecap: "round",
    strokeLinejoin: "round",
    "aria-hidden": "true",
  };
  if (name === "research") {
    return (
      <svg {...common}>
        <path d="M5 19.5V6.8A2.3 2.3 0 0 1 7.3 4.5H18" />
        <path d="M8 8.5h8M8 12h6M8 15.5h7" />
        <path d="M5 19.5h13.2" />
      </svg>
    );
  }
  if (name === "discover") {
    return (
      <svg {...common}>
        <circle cx="11" cy="11" r="6.2" />
        <path d="M16 16.2 20 20" />
      </svg>
    );
  }
  if (name === "library") {
    return (
      <svg {...common}>
        <path d="M5 5.5h4.2v13H5zM10.4 5.5H14v13h-3.6zM15.2 7.2 19 6.4v12.2l-3.8.8z" />
      </svg>
    );
  }
  if (name === "history") {
    return (
      <svg {...common}>
        <circle cx="12" cy="12" r="7.2" />
        <path d="M12 8.2V12l2.6 1.8" />
      </svg>
    );
  }
  if (name === "upload") {
    return (
      <svg {...common}>
        <path d="M12 16V6.5M8.5 9.5 12 6l3.5 3.5" />
        <path d="M5 17.5h14" />
      </svg>
    );
  }
  if (name === "back") {
    return (
      <svg {...common}>
        <path d="M14.5 6 9 12l5.5 6" />
      </svg>
    );
  }
  if (name === "listen") {
    return (
      <svg {...common}>
        <path d="M5 10.5v3M8.5 8v8M12 6.5v11M15.5 8.5v7M19 10.5v3" />
      </svg>
    );
  }
  return null;
}

export function BrandMark() {
  return (
    <svg className="brand-mark" viewBox="0 0 40 40" aria-hidden="true">
      <rect x="1.5" y="1.5" width="37" height="37" fill="#FFFEFA" stroke="#DED5C5" />
      <path d="M8 8.5h7.5v23H8z" fill="#914234" />
      <path d="M18 12h13M18 17.5h11M18 23h13M18 28.5h8" stroke="#244F50" strokeWidth="1.6" />
    </svg>
  );
}
