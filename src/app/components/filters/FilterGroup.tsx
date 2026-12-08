import {ReactNode} from 'react';
import styles from './filterGroup.module.scss';

interface FilterGroupProps {
    /** visible caption and accessible name of the group */
    label: string;
    children: ReactNode;
}

export const FilterGroup = ({label, children}: FilterGroupProps) => (
    <div role="group" aria-label={label} className={styles.group}>
        <span className={styles.caption} aria-hidden="true">{label}</span>
        <div className={styles.items}>{children}</div>
    </div>
);
