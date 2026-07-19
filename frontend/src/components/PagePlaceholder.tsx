export default function PagePlaceholder({
  title,
  description,
  phase,
}: {
  title: string;
  description: string;
  phase: string;
}) {
  return (
    <div>
      <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
      <p className="mt-2 text-neutral-500">{description}</p>
      <div className="mt-8 rounded-xl border border-dashed border-neutral-300 bg-neutral-50 px-6 py-12 text-center text-sm text-neutral-400 dark:border-neutral-700 dark:bg-neutral-900">
        Built in {phase}.
      </div>
    </div>
  );
}
