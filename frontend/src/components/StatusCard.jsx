export default function StatusCard({ title, value, detail, tone = "slate" }) {
  const tones = {
    slate: "border-slate-200",
    green: "border-emerald-300",
    red: "border-red-300",
    amber: "border-amber-300",
  };

  return (
    <section className={`rounded-lg border-l-4 bg-white p-5 shadow-sm ${tones[tone]}`}>
      <p className="text-sm font-medium text-slate-500">{title}</p>
      <p className="mt-2 text-xl font-bold text-navy">{value}</p>
      {detail && <p className="mt-1 text-sm text-slate-600">{detail}</p>}
    </section>
  );
}
