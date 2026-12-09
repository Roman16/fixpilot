import {IClient} from "@/types/client";
import {IVehicle} from "@/types/vehicles";
import {IPagination} from "@/types/common";

export type OrderStatus = "new" | "completed" | "archived";

export type PaymentStatus = "unpaid" | "partial" | "paid";
export type PaymentMethod = "cash" | "card" | "transfer";

export interface IPayment {
    id: string;
    amount: number;
    method: PaymentMethod;
    createdAt: string;
}

export interface IOrdersFilters {
    statuses: OrderStatus[];
    payments?: PaymentStatus[];
    dateFrom?: string;
    dateTo?: string;
    employeeId?: string;
}

export interface IOrder {
    id: string;
    clientId: string;
    client?: IClient;
    vehicleId: string | null;
    vehicle?: IVehicle;
    mileage?: number;
    status: OrderStatus;
    works: IWork[];
    materials: IMaterial[];
    createdAt?: string;
    updatedAt?: string;
    closedAt?: string;
    orderNumber: number;
    /** works + materials, paid so far and the derived payment state (computed by the API) */
    total?: number;
    paid?: number;
    paymentStatus?: PaymentStatus;
    payments?: IPayment[];
}

export interface IWork {
    name?: string;
    price?: number;
    employeeId?: string;
    payoutId?: string;
}

export interface IMaterial {
    name?: string;
    price?: number;
    count?: number;
}

export interface IOrdersResponse {
    data: IOrder[];
    pagination: IPagination;
}
