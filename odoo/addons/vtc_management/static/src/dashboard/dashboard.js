/** @odoo-module **/

import { Component, onMounted, onPatched, onWillStart, onWillUnmount, useRef, useState } from "@odoo/owl";
import { loadBundle } from "@web/core/assets";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

const REFRESH_MS = 60000;
const BAR_COLOR = "#257de0";
const GRID_COLOR = "#e6e6e6";
const TEXT_COLOR = "#666666";

export class VtcDashboard extends Component {
    static template = "vtc_management.Dashboard";
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.revenueRef = useRef("revenue");
        this.hoursRef = useRef("hours");
        this.charts = [];
        this.chartsDirty = true;
        this.periods = [
            { id: "today", label: "Aujourd'hui" },
            { id: "week", label: "7 jours" },
            { id: "month", label: "30 jours" },
            { id: "year", label: "12 mois" },
        ];
        this.state = useState({ period: "week", data: null, busy: false });

        onWillStart(async () => {
            await Promise.all([loadBundle("web.chartjs_lib"), this.load()]);
        });
        onMounted(() => {
            this.drawCharts();
            this.timer = setInterval(() => this.load(), REFRESH_MS);
        });
        onPatched(() => this.drawCharts());
        onWillUnmount(() => {
            clearInterval(this.timer);
            this.destroyCharts();
        });
    }

    async load() {
        const period = this.state.period;
        const data = await this.orm.silent.call("vtc.dashboard", "get_data", [period]);
        // Ignore une réponse arrivée après un changement de période.
        if (period === this.state.period) {
            this.chartsDirty = true;
            this.state.data = data;
        }
    }

    async setPeriod(period) {
        this.state.period = period;
        await this.load();
    }

    get periodLabel() {
        return this.periods.find((p) => p.id === this.state.period).label.toLowerCase();
    }

    get hasRevenue() {
        return this.state.data.revenue.some((point) => point.count);
    }

    get hasHours() {
        return this.state.data.hours.some((point) => point.value);
    }

    // ---------------------------- Affichage ----------------------------
    format(value, kind) {
        const number = (digits) =>
            value.toLocaleString("fr-FR", { minimumFractionDigits: digits, maximumFractionDigits: digits });
        switch (kind) {
            case "money":
                return `${number(value >= 1000 ? 0 : 1)} TND`;
            case "percent":
                return `${number(0)} %`;
            case "rating":
                return value ? `${number(1)} / 5` : "–";
            case "rides":
                return `${number(0)} course${value > 1 ? "s" : ""}`;
            default:
                return number(0);
        }
    }

    formatDelta(delta) {
        return `${delta >= 0 ? "+" : "−"}${Math.abs(delta).toFixed(0)} %`;
    }

    destroyCharts() {
        this.charts.forEach((chart) => chart.destroy());
        this.charts = [];
    }

    drawCharts() {
        if (!this.chartsDirty) {
            return;
        }
        this.chartsDirty = false;
        this.destroyCharts();
        const { revenue, hours } = this.state.data;
        this.drawBars(this.revenueRef.el, revenue, (point) => [
            this.format(point.value, "money"),
            this.format(point.count, "rides"),
        ]);
        this.drawBars(this.hoursRef.el, hours, (point) => this.format(point.value, "rides"));
    }

    drawBars(canvas, points, tooltip) {
        if (!canvas) {
            return;
        }
        this.charts.push(
            new Chart(canvas, {
                type: "bar",
                data: {
                    labels: points.map((point) => point.label),
                    datasets: [
                        {
                            data: points.map((point) => point.value),
                            backgroundColor: BAR_COLOR,
                            borderRadius: 4,
                            maxBarThickness: 28,
                        },
                    ],
                },
                options: {
                    animation: false,
                    maintainAspectRatio: false,
                    interaction: { mode: "index", intersect: false },
                    plugins: {
                        legend: { display: false },
                        tooltip: {
                            displayColors: false,
                            callbacks: { label: (item) => tooltip(points[item.dataIndex]) },
                        },
                    },
                    scales: {
                        x: {
                            grid: { display: false },
                            ticks: { color: TEXT_COLOR, maxRotation: 0, autoSkipPadding: 12 },
                        },
                        y: {
                            beginAtZero: true,
                            border: { display: false },
                            grid: { color: GRID_COLOR },
                            ticks: { color: TEXT_COLOR, precision: 0, maxTicksLimit: 5 },
                        },
                    },
                },
            })
        );
    }

    // ----------------------------- Actions -----------------------------
    open(action) {
        this.action.doAction(action);
    }

    openMenu(xmlid) {
        // La fenêtre d'estimation s'ouvre par-dessus : on rafraîchit à sa fermeture.
        this.action.doAction(xmlid, { onClose: () => this.load() });
    }

    newRide(bookingType) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: bookingType === "scheduled" ? "Nouvelle réservation" : "Nouvelle course",
            res_model: "vtc.ride",
            views: [[false, "form"]],
            context: { default_booking_type: bookingType },
        });
    }

    openRecord(model, id) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: model,
            res_id: id,
            views: [[false, "form"]],
        });
    }

    async assign(ride) {
        if (this.state.busy) {
            return;
        }
        this.state.busy = true;
        try {
            await this.orm.call("vtc.ride", "action_auto_assign", [[ride.id]]);
            this.env.services.notification.add(`Un chauffeur a été affecté à ${ride.client}.`, { type: "success" });
        } finally {
            this.state.busy = false;
            await this.load();
        }
    }
}

registry.category("actions").add("vtc_dashboard", VtcDashboard);
