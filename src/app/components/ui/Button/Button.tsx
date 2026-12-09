import React from 'react';
import styles from './button.module.scss';
import clsx from 'clsx';
import {
    Trash,
    Pencil,
    Plus,
    Loader2,
    Save,
    Eye,
    Printer,
    DollarSign, UserRoundPlus, X, HousePlus, ExternalLink, Link2, Copy
} from 'lucide-react';

export type ButtonVariant = 'default' | 'primary' | 'ghost' | 'danger';

type IconType = 'delete' | 'edit' | 'plus' | 'save' | 'eye' | 'print' | 'pay' | 'addUser' | 'close' | 'addVehicle' | 'external' | 'link' | 'copy';

interface ButtonBaseProps extends Omit<React.ButtonHTMLAttributes<HTMLButtonElement>, 'children'> {
    variant?: ButtonVariant;
    isLoading?: boolean;
}

// Icon-only buttons have no visible text, so an accessible name is required.
interface IconOnlyButtonProps extends ButtonBaseProps {
    iconType: IconType;
    children?: never;
    'aria-label': string;
}

interface ContentButtonProps extends ButtonBaseProps {
    iconType?: IconType;
    children: React.ReactNode;
}

export type ButtonProps = IconOnlyButtonProps | ContentButtonProps;

const icons: Record<IconType, React.JSX.Element> = {
    delete: <Trash/>,
    edit: <Pencil/>,
    plus: <Plus/>,
    save: <Save/>,
    eye: <Eye/>,
    print: <Printer/>,
    pay: <DollarSign/>,
    addUser: <UserRoundPlus/>,
    addVehicle: <HousePlus/>,
    close: <X/>,
    external: <ExternalLink/>,
    link: <Link2/>,
    copy: <Copy/>,
};

export const Button: React.FC<ButtonProps> = ({
                                                  variant = 'default',
                                                  iconType,
                                                  isLoading = false,
                                                  children,
                                                  className,
                                                  disabled,
                                                  ...rest
                                              }) => {
    const iconOnly = !!iconType && !children;

    return (
        <button
            className={clsx(
                styles.button,
                styles[variant],
                iconType && styles.withIcon,
                iconOnly && styles.iconOnly,
                className
            )}
            disabled={isLoading || disabled}
            aria-busy={isLoading || undefined}
            {...rest}
        >
            {isLoading && <Loader2 className={styles.loader} aria-hidden="true"/>}
            {iconType && <span className={styles.icon} aria-hidden="true">{icons[iconType]}</span>}
            {children}
        </button>
    );
};
