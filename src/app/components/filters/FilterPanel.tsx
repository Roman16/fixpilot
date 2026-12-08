import {ReactNode} from 'react';
import {Modal} from '@/app/components/ui/Modal/Modal';
import {Button} from '@/app/components/ui/Button/Button';
import styles from './filterPanel.module.scss';

interface FilterPanelProps {
    children: ReactNode;
    onReset: () => void;
    onClose: () => void;
    canReset: boolean;
}

/** Local (not in modalMap) sheet bound to live page state; the Modal gives focus trap, Escape and focus return. */
export const FilterPanel = ({children, onReset, onClose, canReset}: FilterPanelProps) => (
    <Modal
        headerText="Фільтри"
        className={styles.sheet}
        onClose={onClose}
        footer={
            <div className={styles.footer}>
                <Button onClick={onReset} disabled={!canReset}>Скинути</Button>
                <Button variant="primary" onClick={onClose}>Готово</Button>
            </div>
        }
    >
        <div className={styles.content}>{children}</div>
    </Modal>
);
