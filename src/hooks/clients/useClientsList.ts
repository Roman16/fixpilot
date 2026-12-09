import {useQuery} from '@tanstack/react-query';
import {IClientsResponse, IClientsFilters} from "@/types/client";
import clientsService from "@/services/clientsService";

export const useClientsList = (
    page?: number,
    limit?: number,
    search: string = "",
    filters?: IClientsFilters
) => {
    return useQuery<IClientsResponse>({
        queryKey: ['clients', page, limit, search, filters],
        queryFn: () => clientsService.getClients(page, limit, search, filters),
        placeholderData: (previousData) => previousData,
    });
};