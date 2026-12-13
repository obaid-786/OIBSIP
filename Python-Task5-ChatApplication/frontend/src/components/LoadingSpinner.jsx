export default function LoadingSpinner({ fullScreen = false }) {
  const spinner = (
    <div className="w-8 h-8 border-2 border-slate-700 border-t-indigo-500 rounded-full animate-spin" />
  )

  if (fullScreen) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-950">
        {spinner}
      </div>
    )
  }

  return <div className="flex items-center justify-center p-6">{spinner}</div>
}