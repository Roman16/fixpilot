import {useQuery} from '@tanstack/react-query';
import dashboardService from '@/services/dashboardService';
import {IDashboard} from '@/types/dashboard';

export const useDashboard = () => {
    return useQuery<IDashboard>({
        queryKey: ['dashboard'],
        queryFn: () => dashboardService.getDashboard(),
    });
};
