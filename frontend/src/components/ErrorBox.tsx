export function ErrorBox({ message }: { message: string }) {
  return (
    <div className="rounded-lg border border-red-300 bg-red-50 p-4 text-red-700">
      <p className="font-medium">Ошибка</p>
      <p className="text-sm">{message}</p>
    </div>
  );
}
