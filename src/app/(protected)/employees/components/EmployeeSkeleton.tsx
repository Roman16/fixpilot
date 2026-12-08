import styles from '../employees.module.scss'
import clsx from "clsx";
import {Skeleton} from "@/app/components/ui";

export const EmployeeSkeleton = () => {
    return (<div className={clsx(styles.employeeItem, styles.skeleton)} aria-hidden="true">
        <Skeleton circle width={48} height={48}/>

        <div className={styles.employeeInfo}>
            <Skeleton width={140} height={20}/>
            <Skeleton width={100} height={14}/>
        </div>

        <Skeleton height={16}/>
    </div>)
}
