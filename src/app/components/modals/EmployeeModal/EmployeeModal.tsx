import {Modal} from "@/app/components/ui/Modal/Modal";
import {useModalStore} from "@/store/modalStore";
import styles from "./employeeModal.module.scss";
import {IEmployee, IEmployeeFormValues} from "@/types/employee";
import {EmployeeForm} from "@/app/components/forms/EmployeeForm/EmployeeForm";
import {useEmployeesMutations} from "@/hooks/employees/useEmployeesMutations";
import {FC, useState} from "react";
import {FormError} from "@/app/components/ui";

interface EmployeeModalProps {
    modalId: string;
    modalProps: IEmployee;
}

export const EmployeeModal: FC<EmployeeModalProps> = ({modalId, modalProps: employee}) => {
    const {closeModal} = useModalStore()
    const {createEmployee, updateEmployee} = useEmployeesMutations();
    const [error, setError] = useState<string | null>(null);

    const submitHandler = async (data: IEmployeeFormValues) => {
        setError(null);

        try {
            if (employee?.id) {
                await updateEmployee.mutateAsync({...data, id: employee.id});
            } else {
                await createEmployee.mutateAsync(data);
            }

            closeModal(modalId)
        } catch (e) {
            // the axios interceptor already toasted: keep the modal open and show the message inline
            setError(e instanceof Error ? e.message : 'Не вдалося зберегти');
        }
    };

    return (<Modal headerText={employee?.id ? employee.name : 'Новий працівник'} className={styles.modal}>
        <EmployeeForm
            employee={employee}
            errorSlot={<FormError>{error}</FormError>}
            onSubmit={submitHandler}
            onClose={() => closeModal()}
            loading={createEmployee.isPending || updateEmployee.isPending}
        />
    </Modal>)
}