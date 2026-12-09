import {IPagination} from "@/types/common";
import {IVehicle} from "@/types/vehicles";

export interface IClient {
    id: string;
    name: string;
    phone: string;
    comment?: string;
    visitAt?: string;
    vehicles?: IVehicle[];
    /** owed for completed / archived orders that are not fully paid */
    debt?: number;
}

export interface IClientsFilters {
    visitFrom?: string;
    visitTo?: string;
    noVisitDays?: number;
    inProgress?: boolean;
    hasDebt?: boolean;
}

export interface IClientsResponse {
    data: IClient[];
    pagination: IPagination;
}
