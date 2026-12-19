export default function App() {
  return (
    <main className="min-h-screen flex items-center justify-center p-6">
      <div className="max-w-lg w-full rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
        <span className="inline-block rounded-full bg-indigo-50 px-3 py-1 text-xs font-medium text-indigo-700">
          Phase 1 &amp; 2 Scaffold Complete
        </span>
        <h1 className="mt-4 text-3xl font-bold tracking-tight text-slate-900">
          InternLens
        </h1>
        <p className="mt-2 text-sm text-slate-600">
          Automated Internship &amp; Job Application Tracker with a Resume
          Matcher for B.Tech. students. Frontend views will be built in Phase 6
          once the matching engine and FastAPI routes are ready.
        </p>
      </div>
    </main>
  );
}
