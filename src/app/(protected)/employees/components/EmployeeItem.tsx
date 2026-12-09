import {IEmployee} from "@/types/employee";
import {FC, useId, useState} from "react";
import styles from '../employees.module.scss'
import {Button} from "@/app/components/ui";
import {ChevronDown} from "lucide-react";
import {Loader} from "@/app/components/ui/Loader/Loader";
import {Payouts} from "./Payouts";
import clsx from "clsx";

interface IEmployeeItemProps {
    employee: IEmployee,
    onEdit: () => void,
    onDelete: () => void,
    onPaid: () => void,
    isDeleting: boolean | null,
}

export const EmployeeItem: FC<IEmployeeItemProps> = ({employee, onEdit, onDelete, onPaid, isDeleting}) => {
    const [isPayoutsOpen, setIsPayoutsOpen] = useState(false);

    const payoutsId = useId();

    const handlePayoutsOpen = () => setIsPayoutsOpen(!isPayoutsOpen);

    return (<div className={styles.employeeItem}>
        <div className={styles.row}>
            <div className={styles.icon} aria-hidden="true">
                {employee.name?.[0] ?? 'E'}
            </div>
        </div>

        <div className={styles.employeeInfo}>
            <h3>
                {employee.role} {employee.name}
            </h3>
            <p>
                {employee.phone}
            </p>
        </div>


        <div className={styles.commission}>
            Комісія

            <span>{employee.commissionRate}%</span>
        </div>

        <div className={clsx(styles.history, {
            [styles.historyOpened]: isPayoutsOpen
        })}>
            <button
                type="button"
                className={styles.historyBtn}
                onClick={handlePayoutsOpen}
                aria-expanded={isPayoutsOpen}
                aria-controls={payoutsId}
            >
                Історія виплат
                <i><ChevronDown aria-hidden="true"/></i>
            </button>

            <Payouts id={payoutsId} payouts={employee.payouts} isOpen={isPayoutsOpen}/>
        </div>

        <div className={styles.actions}>
            <Button
                title={'Розрахувати'}
                aria-label={'Розрахувати працівника'}
                onClick={onPaid}
                iconType={'pay'}
            />
            <Button
                title={'Редагувати'}
                aria-label={'Редагувати працівника'}
                onClick={onEdit}
                iconType={'edit'}
            />

            <Button
                title={'Видалити'}
                aria-label={'Видалити працівника'}
                onClick={onDelete}
                iconType={'delete'}
            />
        </div>

        {isDeleting && <Loader className={styles.loader}/>}
    </div>)
}