import {X} from 'lucide-react';
import styles from './filterChip.module.scss';

interface FilterChipProps {
    label: string;
    onRemove: () => void;
}

export const FilterChip = ({label, onRemove}: FilterChipProps) => (
    <span className={styles.chip}>
        <span className={styles.label}>{label}</span>
        <button
            type="button"
            className={styles.remove}
            aria-label={`Прибрати фільтр: ${label}`}
            onClick={onRemove}
        >
            <X aria-hidden="true"/>
        </button>
    </span>
);
