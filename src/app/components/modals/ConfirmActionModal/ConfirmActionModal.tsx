import {Modal} from "@/app/components/ui/Modal/Modal";
import {useModalStore} from "@/store/modalStore";
import styles from "./confirmActionModal.module.scss";
import {Button} from "@/app/components/ui";
import {FolderX} from "lucide-react";
import {FC, ReactNode} from "react";
import clsx from "clsx";

interface ConfirmActionModalProps {
    modalId: string ;
    modalProps: {
        text: string | ReactNode | undefined;
        resolve: (value: boolean) => void;
        variant?: 'primary' | 'danger';
        confirmText?: string;
    }
}

export const ConfirmActionModal: FC<ConfirmActionModalProps> = ({modalProps, modalId}) => {
    const closeConfirm = useModalStore(state => state.closeConfirm)
    const variant = modalProps.variant ?? 'primary';

    const handleConfirm = () => {
        modalProps.resolve?.(true);
        closeConfirm(modalId);
    };

    // close button, Escape and overlay click all end up here
    const handleCancel = () => {
        modalProps.resolve?.(false);
        closeConfirm(modalId);
    };

    return (<Modal className={styles.modal} ariaLabel="Підтвердження дії" onClose={handleCancel}>
        <div className={clsx(styles.text, {[styles.danger]: variant === 'danger'})}>
            <FolderX aria-hidden="true" />

            {modalProps.text}
        </div>

        <div className={styles.actions}>
            {/* initial focus goes to the safe option */}
            <Button
                type={'button'}
                data-autofocus
                onClick={handleCancel}
            >
                Скасувати
            </Button>

            <Button
                type="button"
                variant={variant}
                onClick={handleConfirm}
            >
                {modalProps.confirmText ?? 'Підтвердити'}
            </Button>
        </div>
    </Modal>)
}
