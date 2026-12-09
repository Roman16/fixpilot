import { useMutation, useQueryClient } from '@tanstack/react-query';
import ordersService from '@/services/ordersService';
import { IOrder, PaymentMethod } from '@/types/order';

export const useOrdersMutations = () => {
    const queryClient = useQueryClient();

    const createOrder = useMutation({
        mutationFn: (data: IOrder) => ordersService.createOrder(data),
        onSuccess: () => queryClient.invalidateQueries({ queryKey: ['orders'] }),
    });

    const updateOrder = useMutation({
        mutationFn: (data: IOrder) => ordersService.updateOrder(data),
        onSuccess: () => queryClient.invalidateQueries({ queryKey: ['orders'] }),
    });

    const deleteOrder = useMutation({
        mutationFn: (id: string) => ordersService.deleteOrder(id),
        onSuccess: () => queryClient.invalidateQueries({ queryKey: ['orders'] }),
    });

    const refresh = () => {
        queryClient.invalidateQueries({ queryKey: ['orders'] });
        queryClient.invalidateQueries({ queryKey: ['dashboard'] });
        queryClient.invalidateQueries({ queryKey: ['clients'] });
    };

    const duplicateOrder = useMutation({
        mutationFn: (id: string) => ordersService.duplicateOrder(id),
        onSuccess: refresh,
    });

    const addPayment = useMutation({
        mutationFn: (v: { id: string; amount: number; method: PaymentMethod }) => ordersService.addPayment(v.id, v.amount, v.method),
        onSuccess: refresh,
    });

    const deletePayment = useMutation({
        mutationFn: (v: { id: string; paymentId: string }) => ordersService.deletePayment(v.id, v.paymentId),
        onSuccess: refresh,
    });

    return { createOrder, updateOrder, deleteOrder, duplicateOrder, addPayment, deletePayment };
};
