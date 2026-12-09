import {baseService} from "@/services/baseService";
import {IOrdersResponse, IOrder, IOrdersFilters, PaymentMethod} from "@/types/order";


class ordersService extends baseService {
    getOrders(page: number = 1, limit: number = 20, search: string = "", vehicleId: string = "", filters?: IOrdersFilters) {
        const params: Record<string, string | number> = {page, limit, search, vehicleId};
        if (filters?.statuses?.length) params.status = filters.statuses.join(',');
        if (filters?.payments?.length) params.payment = filters.payments.join(',');
        if (filters?.dateFrom) params.dateFrom = filters.dateFrom;
        if (filters?.dateTo) params.dateTo = filters.dateTo;
        if (filters?.employeeId) params.employeeId = filters.employeeId;

        return this.get<IOrdersResponse>('/orders', {params});
    }

    createOrder(data: IOrder) {
        return this.post('/orders', data);
    }

    updateOrder(data: IOrder,) {
        return this.patch(`/orders/${data.id}`, data);
    }

    duplicateOrder(id: string) {
        return this.post<{ data: IOrder }>(`/orders/${id}/duplicate`);
    }

    addPayment(id: string, amount: number, method: PaymentMethod) {
        return this.post<{ data: IOrder }>(`/orders/${id}/payments`, {amount, method});
    }

    deletePayment(id: string, paymentId: string) {
        return this.delete<{ data: IOrder }>(`/orders/${id}/payments/${paymentId}`);
    }

    deleteOrder(id: string) {
        return this.delete(`/orders/${id}`);
    }

}

export default new ordersService();