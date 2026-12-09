export interface IDashboardKpis {
    revenue: number;
    revenuePrev: number;
    completed: number;
    completedPrev: number;
    avgCheck: number;
    inWork: number;
    clients: number;
    newClients: number;
    debt: number;
    debtOrders: number;
}

export interface IDashboardDebtor {
    id: string;
    name: string;
    phone: string;
    debt: number;
    orders: number;
}

export interface IDashboardMonth {
    /** YYYY-MM */
    month: string;
    revenue: number;
    completed: number;
}

export interface IDashboardEmployee {
    id: string;
    name: string;
    amount: number;
    works: number;
}

export interface IDashboard {
    kpis: IDashboardKpis;
    monthly: IDashboardMonth[];
    statuses: { new: number; completed: number; archived: number };
    topEmployees: IDashboardEmployee[];
    debtors: IDashboardDebtor[];
}
