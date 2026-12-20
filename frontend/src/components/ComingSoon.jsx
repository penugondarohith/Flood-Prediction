export default function ComingSoon({ title, children }) {
  return (
    <div>
      <h1 className="text-2xl font-bold text-navy">{title}</h1>
      <div className="mt-6 rounded-lg border border-amber-200 bg-amber-50 p-6 text-amber-900">
        <p className="font-semibold">Coming in a future phase</p>
        <p className="mt-2 text-sm">This module is not available until verified data or model artifacts are present.</p>
        {children}
      </div>
    </div>
  );
}
