import {baseService} from "@/services/baseService";
import {IClientsResponse, IClient, IClientsFilters} from "@/types/client";
import {IVehicle} from "@/types/vehicles";


class clientsService extends baseService {
    getClients(page: number = 1, limit: number = 20, search: string = "", filters?: IClientsFilters) {
        const params: Record<string, string | number> = {page, limit, search};
        if (filters?.visitFrom) params.visitFrom = filters.visitFrom;
        if (filters?.visitTo) params.visitTo = filters.visitTo;
        if (filters?.noVisitDays) params.noVisitDays = filters.noVisitDays;
        if (filters?.inProgress) params.inProgress = 'true';
        if (filters?.hasDebt) params.hasDebt = 'true';

        return this.get<IClientsResponse>('/clients', {params});
    }

    createClient(data: IClient) {
        return this.post<{data: IClient}>('/clients', data);
    }

    updateClient(data: IClient,) {
        return this.patch(`/clients/${data.id}`, data);
    }

    deleteClient(id: string) {
        return this.delete(`/clients/${id}`);
    }

    createVehicle(data: {clientId: string, vehicle: IVehicle}) {
        return this.post(`/clients/${data.clientId}/vehicles`, data.vehicle);
    }

    updateVehicle(data: { vehicle: IVehicle}) {
        return this.patch(`/vehicles/${data.vehicle.id}`, data.vehicle);
    }

    shareVehicle(vehicleId: string) {
        return this.post<{token: string}>(`/vehicles/${vehicleId}/share`);
    }

    deleteVehicle(data: {clientId: string, vehicleId: string}) {
        return this.delete(`/clients/${data.clientId}/vehicles/${data.vehicleId}`);
    }

}

export default new clientsService();