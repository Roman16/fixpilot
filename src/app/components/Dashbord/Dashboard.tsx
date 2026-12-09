"use client"

import React from "react";
import {Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis} from "recharts";
import {BarChart3} from "lucide-react";
import styles from "./dashboard.module.scss";
import {Card} from "@/app/components/Dashbord/components/Card";
import {EmptyState, Skeleton} from "@/app/components/ui";
import {useDashboard} from "@/hooks/dashboard/useDashboard";
import {formatUAH} from "@/utils/formatNumber";
import {IDashboard} from "@/types/dashboard";

const MONTHS = ["Січ", "Лют", "Бер", "Кві", "Тра", "Чер", "Лип", "Сер", "Вер", "Жов", "Лис", "Гру"];
const monthLabel = (key: string) => MONTHS[Number(key.slice(5)) - 1];

const uah = (v: number) => `${formatUAH(v)} ₴`;

/** "+12%" / "−8%" compared to the previous month; no percentage when there is nothing to compare to. */
const delta = (cur: number, prev: number): { text: string; tone: 'neutral' | 'up' | 'down' } => {
    if (!prev) return {text: cur ? 'минулого місяця не було' : 'без змін', tone: 'neutral'};
    const pct = Math.round((cur - prev) / prev * 100);
    if (pct === 0) return {text: 'як і минулого місяця', tone: 'neutral'};
    return {text: `${pct > 0 ? '+' : '−'}${Math.abs(pct)}% до минулого місяця`, tone: pct > 0 ? 'up' : 'down'};
};

const STATUS_ROWS = [
    {key: 'new', label: 'В роботі', color: 'var(--color-info)'},
    {key: 'completed', label: 'Виконані', color: 'var(--color-success)'},
    {key: 'archived', label: 'Архів', color: 'var(--color-text-muted)'},
] as const;

const ChartTooltip = ({active, payload}: { active?: boolean; payload?: { payload: { month: string; revenue: number; completed: number } }[] }) => {
    if (!active || !payload?.length) return null;
    const {month, revenue, completed} = payload[0].payload;
    return (<div className={styles.tooltip}>
        <strong>{monthLabel(month)} {month.slice(0, 4)}</strong>
        <span>Виручка: {uah(revenue)}</span>
        <span>Виконано замовлень: {completed}</span>
    </div>);
};

const DashboardSkeleton = () => (
    <div className={styles.dashboardWrapper} aria-busy="true" aria-label="Завантаження статистики">
        <div className={styles.cardList}>
            {Array.from({length: 4}, (_, i) => <Skeleton key={i} height={116} className={styles.skeletonCard}/>)}
        </div>
        <Skeleton height={340} className={styles.skeletonCard}/>
    </div>
);

const Content = ({data}: { data: IDashboard }) => {
    const {kpis, monthly, statuses, topEmployees, debtors} = data;
    const revenueDelta = delta(kpis.revenue, kpis.revenuePrev);
    const completedDelta = delta(kpis.completed, kpis.completedPrev);
    const totalOrders = statuses.new + statuses.completed + statuses.archived;
    const hasRevenue = monthly.some(m => m.revenue > 0);
    const maxAmount = Math.max(...topEmployees.map(e => e.amount), 1);

    return (
        <div className={styles.dashboardWrapper}>
            <div className={styles.cardList}>
                <Card title="Виручка за місяць" value={uah(kpis.revenue)} hint={revenueDelta.text} tone={revenueDelta.tone}/>
                <Card title="Виконано за місяць" value={kpis.completed} hint={completedDelta.text} tone={completedDelta.tone}/>
                <Card title="Середній чек" value={uah(kpis.avgCheck)} hint="за виконаними цього місяця"/>
                <Card title="Борги клієнтів" value={uah(kpis.debt)}
                      hint={kpis.debtOrders ? `Неоплачених замовлень: ${kpis.debtOrders}` : 'Боргів немає'}
                      tone={kpis.debt > 0 ? 'down' : 'up'}/>
                <Card title="Зараз у роботі" value={kpis.inWork} hint={`Клієнтів: ${kpis.clients}${kpis.newClients ? `, нових цього місяця: ${kpis.newClients}` : ''}`}/>
            </div>

            <section className={styles.panel} aria-labelledby="revenue-title">
                <h2 id="revenue-title" className={styles.panelTitle}>Виручка за 6 місяців</h2>
                {hasRevenue ? (
                    <div className={styles.chart} role="img"
                         aria-label={`Виручка за місяцями: ${monthly.map(m => `${monthLabel(m.month)} ${uah(m.revenue)}`).join(', ')}`}>
                        <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={monthly} margin={{top: 8, right: 8, left: 0, bottom: 0}}>
                                <CartesianGrid vertical={false} stroke="var(--color-border)"/>
                                <XAxis dataKey="month" tickFormatter={monthLabel} tickLine={false} axisLine={false}
                                       tick={{fill: 'var(--color-text-secondary)', fontSize: 13}}/>
                                <YAxis width={56} tickLine={false} axisLine={false}
                                       tickFormatter={(v: number) => v >= 1000 ? `${Math.round(v / 1000)}к` : String(v)}
                                       tick={{fill: 'var(--color-text-secondary)', fontSize: 13}}/>
                                <Tooltip cursor={{fill: 'var(--color-surface-2)'}} content={<ChartTooltip/>}/>
                                <Bar dataKey="revenue" fill="var(--color-accent)" radius={[6, 6, 0, 0]} maxBarSize={56}/>
                            </BarChart>
                        </ResponsiveContainer>
                    </div>
                ) : (
                    <EmptyState icon={<BarChart3 size={32}/>} title="Поки немає виконаних замовлень"
                                text="Виручка з'явиться, коли перші замовлення стануть виконаними."/>
                )}
            </section>

            <div className={styles.split}>
                <section className={styles.panel} aria-labelledby="top-title">
                    <h2 id="top-title" className={styles.panelTitle}>Майстри цього місяця</h2>
                    {topEmployees.length ? (
                        <ol className={styles.rank}>
                            {topEmployees.map(e => (
                                <li key={e.id} className={styles.rankItem}>
                                    <div className={styles.rankRow}>
                                        <span className={styles.rankName}>{e.name}</span>
                                        <span className={styles.rankValue}>{uah(e.amount)}</span>
                                    </div>
                                    <div className={styles.bar} aria-hidden="true">
                                        <span style={{width: `${Math.max(4, e.amount / maxAmount * 100)}%`}}/>
                                    </div>
                                    <span className={styles.rankMeta}>Робіт: {e.works}</span>
                                </li>
                            ))}
                        </ol>
                    ) : <p className={styles.muted}>Цього місяця ще немає виконаних робіт з призначеним майстром.</p>}
                </section>

                <section className={styles.panel} aria-labelledby="debt-title">
                    <h2 id="debt-title" className={styles.panelTitle}>Боржники</h2>
                    {debtors.length ? (
                        <ul className={styles.debtors}>
                            {debtors.map(d => (
                                <li key={d.id}>
                                    <div>
                                        <span className={styles.rankName}>{d.name}</span>
                                        <span className={styles.rankMeta}>{d.phone || 'без телефону'} · замовлень: {d.orders}</span>
                                    </div>
                                    <b className={styles.debtValue}>{uah(d.debt)}</b>
                                </li>
                            ))}
                        </ul>
                    ) : <p className={styles.muted}>Усі виконані замовлення оплачені.</p>}
                </section>

                <section className={styles.panel} aria-labelledby="status-title">
                    <h2 id="status-title" className={styles.panelTitle}>Замовлення за статусом</h2>
                    {totalOrders ? (<>
                        <div className={styles.segments} aria-hidden="true">
                            {STATUS_ROWS.filter(r => statuses[r.key] > 0).map(r => (
                                <span key={r.key} style={{flex: statuses[r.key], background: r.color}}/>
                            ))}
                        </div>
                        <ul className={styles.legend}>
                            {STATUS_ROWS.map(r => (
                                <li key={r.key}>
                                    <span className={styles.dot} style={{background: r.color}} aria-hidden="true"/>
                                    <span>{r.label}</span>
                                    <strong>{statuses[r.key]}</strong>
                                </li>
                            ))}
                        </ul>
                    </>) : <p className={styles.muted}>Замовлень ще немає.</p>}
                </section>
            </div>
        </div>
    );
};

export const Dashboard: React.FC = () => {
    const {data, isLoading} = useDashboard();

    if (isLoading || !data) return <DashboardSkeleton/>;
    return <Content data={data}/>;
};
