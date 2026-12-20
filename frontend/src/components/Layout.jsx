import { NavLink, Outlet } from "react-router-dom";

const links = [
  ["Dashboard", "/"],
  ["Monitoring", "/monitoring"],
  ["Alert Center", "/alerts"],
  ["Flood Detection", "/detection"],
  ["Flood Prediction", "/prediction"],
  ["Flood Risk Map", "/risk-map"],
  ["Historical Analysis", "/historical"],
  ["Environmental Data", "/environmental"],
  ["Model Performance", "/performance"],
  ["About Project", "/about"],
];

export default function Layout() {
  return (
    <div className="min-h-screen lg:flex">
      <aside className="bg-navy text-white lg:w-64 lg:min-h-screen">
        <div className="px-5 py-5 border-b border-slate-600">
          <p className="text-xs uppercase tracking-widest text-cyan-300">Phase 5</p>
          <p className="mt-1 font-semibold">Flood Intelligence</p>
        </div>
        <nav className="grid grid-cols-2 gap-1 p-3 lg:block">
          {links.map(([label, path]) => (
            <NavLink
              key={path}
              to={path}
              className={({ isActive }) =>
                `block rounded px-3 py-2 text-sm ${isActive ? "bg-aqua text-white" : "text-slate-200 hover:bg-slate-700"}`
              }
            >
              {label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="flex-1 p-4 md:p-8">
        <Outlet />
      </main>
    </div>
  );
}
