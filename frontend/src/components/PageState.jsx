export default function PageState({ loading, error, children }) {
  if (loading) {
    return <div className="rounded-lg bg-white p-6 text-slate-600 shadow-sm">Loading backend data...</div>;
  }
  if (error) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-6 text-red-700">
        <strong>Backend unavailable.</strong>
        <p className="mt-1 text-sm">{error}</p>
      </div>
    );
  }
  return children;
}
