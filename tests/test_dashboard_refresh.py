from views.dashboard_view import DashboardView


def test_refresh_dashboard_marks_pending_when_dashboard_is_not_active():
    view = object.__new__(DashboardView)
    view.current_view = "clients"
    view.dashboard_refresh_pending = False

    def fake_load_view(view_name):
        return view_name

    view._load_view = fake_load_view

    view.refresh_dashboard()

    assert view.dashboard_refresh_pending is True
