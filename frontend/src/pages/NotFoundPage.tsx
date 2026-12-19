import { Icon } from "../components/icons";
import { navigate } from "../lib/router";

export function NotFoundPage() {
  return (
    <div className="page-stack">
      <section className="empty-state not-found">
        <span className="not-found-code">404</span>
        <h1>صفحه مورد نظر پیدا نشد</h1>
        <p>
          مسیر درخواستی در سامانه AirPart وجود ندارد یا ممکن است جابه‌جا شده باشد.
        </p>
        <button
          type="button"
          className="button button-primary"
          onClick={() => navigate("/dashboard")}
        >
          <Icon name="arrowLeft" size={16} />
          بازگشت به داشبورد
        </button>
      </section>
    </div>
  );
}
