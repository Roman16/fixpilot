'use client';

import {useModalStore} from '@/store/modalStore';
import {ClientModal} from '@/app/components/modals/ClientModal/ClientModal';
import {ConfirmActionModal} from "@/app/components/modals/ConfirmActionModal/ConfirmActionModal";
import {OrderModal} from "@/app/components/modals/OrderModal/OrderModal";
import {EmployeeModal} from "@/app/components/modals/EmployeeModal/EmployeeModal";
import {PayoutsModal} from "@/app/components/modals/PayoutsModal/PayoutsModal";
import {VehiclesModal} from "@/app/components/modals/VehiclesModal/VehiclesModal";
import {PaymentModal} from "@/app/components/modals/PaymentModal/PaymentModal";
import {ModalContext} from "@/app/components/ui/Modal/ModalContext";

const modalMap = {
    confirmAction: ConfirmActionModal,
    clientModal: ClientModal,
    orderModal: OrderModal,
    employeeModal: EmployeeModal,
    payoutsModal: PayoutsModal,
    vehiclesModal: VehiclesModal,
    paymentModal: PaymentModal,
};

export const ModalContainer = () => {
    const modals = useModalStore(state => state.modals);

    return (
        <>
            {modals.map((modal, index) => {
                const Component = modalMap[modal.type];
                if (!Component) return null;

                return (
                    <ModalContext.Provider
                        key={modal.id}
                        value={{id: modal.id, index, isTop: index === modals.length - 1}}
                    >
                        <Component
                            {...modal.props}
                            modalProps={modal.props}
                            modalId={modal.id}
                        />
                    </ModalContext.Provider>
                );
            })}
        </>
    );
};
