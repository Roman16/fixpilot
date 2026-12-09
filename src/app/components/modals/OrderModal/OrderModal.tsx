import styles from "./orderModal.module.scss";
import {Modal} from "@/app/components/ui/Modal/Modal";
import {OrderForm} from "@/app/components/forms/OrderForm/OrderForm";
import {useModalStore} from "@/store/modalStore";
import {IOrder} from "@/types/order";
import {useOrdersMutations} from "@/hooks/orders/useOrdersMutations";
import {FC, useRef, useState} from "react";
import {FormError} from "@/app/components/ui";

interface OrderModalProps {
    modalProps?: IOrder;
}

export const OrderModal: FC<OrderModalProps> = ({modalProps: order}) => {
    const closeModal = useModalStore(state => state.closeModal)
    const openConfirm = useModalStore(state => state.openConfirm)
    const isDirty = useRef(false);
    const [error, setError] = useState<string | null>(null);

    const {createOrder, updateOrder} = useOrdersMutations();

    const submitHandler = async (data: IOrder) => {
        setError(null);

        try {
            if (order?.id) {
                await updateOrder.mutateAsync({...data, id: order.id});
            } else {
                await createOrder.mutateAsync(data);
            }

            closeModal()
        } catch (e) {
            // the axios interceptor already toasted: keep the modal open and show the message inline
            setError(e instanceof Error ? e.message : 'Не вдалося зберегти замовлення');
        }
    };

    // overlay click / Escape must not silently drop a half-filled form
    const dismissHandler = async () => {
        if (isDirty.current) {
            const confirmed = await openConfirm('Закрити без збереження?', {
                variant: 'danger',
                confirmText: 'Закрити без збереження'
            });
            if (!confirmed) return;
        }

        closeModal()
    };

    return (<Modal
        onClose={dismissHandler}
        headerText={order && order?.id ? `Замовлення на ${order.vehicle?.brand} ${order.vehicle?.model}` : 'Нове замовлення'}
        className={styles.modal}>
        <OrderForm
            order={order}
            loading={createOrder.isPending || updateOrder.isPending}
            errorSlot={<FormError>{error}</FormError>}

            onDirtyChange={(dirty) => {
                isDirty.current = dirty
            }}
            onSubmit={submitHandler}
            onClose={dismissHandler}
        />
    </Modal>)
}