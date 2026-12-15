import toast from "react-hot-toast";
import { useNavigate } from "react-router-dom";
import { useCreateAsset } from "../api/hooks";
import { AssetForm, emptyAsset } from "../components/forms/AssetForm";
import { Button } from "../components/ui/Button";
import { PageHeader } from "../components/ui/Layout";

export default function AssetCreate() {
  const navigate = useNavigate();
  const create = useCreateAsset();

  return (
    <>
      <PageHeader title="Register IT asset" subtitle="Add a company-owned device to the central inventory." back={{ to: "/assets", label: "IT Assets" }} />
      <div className="card max-w-4xl">
        <div className="p-6">
          <AssetForm
            id="asset-create"
            mode="create"
            initial={emptyAsset()}
            onSubmit={async (body) => {
              const res = await create.mutateAsync(body);
              toast.success(res.message ?? "Asset registered");
              navigate(`/assets/${res.data.id}`);
            }}
          />
        </div>
        <div className="flex justify-end gap-2 rounded-b-xl border-t border-slate-100 bg-slate-50/60 px-6 py-3">
          <Button variant="secondary" onClick={() => navigate("/assets")} disabled={create.isPending}>Cancel</Button>
          <Button type="submit" form="asset-create" loading={create.isPending}>Register asset</Button>
        </div>
      </div>
    </>
  );
}
