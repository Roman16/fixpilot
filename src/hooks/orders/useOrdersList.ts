import { useQuery } from '@tanstack/react-query';
import ordersService from '@/services/ordersService';
import { IOrdersResponse, IOrdersFilters } from '@/types/order';

export const useOrdersList = (
    page?: number,
    limit?: number,
    search: string = "",
    vehicleId?: string,
    filters?: IOrdersFilters,
) => {
    return useQuery<IOrdersResponse>({
        queryKey: ['orders', page, limit, search, vehicleId, filters],
        queryFn: () => ordersService.getOrders(page, limit, search, vehicleId, filters),
        placeholderData: prev => prev,
    });
};
