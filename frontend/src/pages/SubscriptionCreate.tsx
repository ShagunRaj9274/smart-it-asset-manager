import toast from "react-hot-toast";
import { useNavigate } from "react-router-dom";
import { useCreateSubscription } from "../api/hooks";
import { SubscriptionForm, emptySubscription } from "../components/forms/SubscriptionForm";
import { Button } from "../components/ui/Button";
import { PageHeader } from "../components/ui/Layout";

export default function SubscriptionCreate() {
  const navigate = useNavigate();
  const create = useCreateSubscription();
  return (
    <>
      <PageHeader title="Add subscription" subtitle="Track a recurring software, cloud or service subscription." back={{ to: "/subscriptions", label: "Subscriptions" }} />
      <div className="card max-w-4xl">
        <div className="p-6">
          <SubscriptionForm
            id="subscription-create"
            mode="create"
            initial={emptySubscription()}
            onSubmit={async (body) => {
              const res = await create.mutateAsync(body);
              toast.success(res.message ?? "Subscription created");
              navigate(`/subscriptions/${res.data.id}`);
            }}
          />
        </div>
        <div className="flex justify-end gap-2 rounded-b-xl border-t border-slate-100 bg-slate-50/60 px-6 py-3">
          <Button variant="secondary" onClick={() => navigate("/subscriptions")} disabled={create.isPending}>Cancel</Button>
          <Button type="submit" form="subscription-create" loading={create.isPending}>Create subscription</Button>
        </div>
      </div>
    </>
  );
}
