"use client"
import {ReactNode, useContext, useEffect, useId, useRef} from "react";
import styles from './modal.module.scss'
import {useModalStore} from "@/store/modalStore";
import {X} from 'lucide-react';
import clsx from "clsx";
import {ModalContext} from "./ModalContext";

type ModalProps = {
    children: ReactNode;
    headerText?: ReactNode | string;
    /** accessible name when there is no visible header */
    ariaLabel?: string;
    className?: string;
    /** sticky actions area below the scrollable body */
    footer?: ReactNode;
    /** close button; defaults to closing this modal */
    onClose?: () => void;
    /** Escape and overlay click; defaults to `onClose` */
    onDismiss?: () => void;
}

const FOCUSABLE = [
    'a[href]',
    'button:not([disabled])',
    'input:not([disabled]):not([type="hidden"])',
    'textarea:not([disabled])',
    'select:not([disabled])',
    '[tabindex]:not([tabindex="-1"])',
].join(',');

let scrollLocks = 0;
let previousOverflow = '';

export const Modal = ({
                          children,
                          headerText,
                          ariaLabel,
                          className,
                          footer,
                          onClose,
                          onDismiss,
                      }: ModalProps) => {
    const closeModal = useModalStore(state => state.closeModal);
    const {id, index, isTop} = useContext(ModalContext);

    const titleId = useId();
    const dialogRef = useRef<HTMLDivElement>(null);
    const pressedOnOverlay = useRef(false);

    const handleClose = onClose ?? (() => closeModal(id));
    const handleDismiss = onDismiss ?? handleClose;

    // keep the latest handlers without re-subscribing the key listener
    const dismissRef = useRef(handleDismiss);
    useEffect(() => {
        dismissRef.current = handleDismiss;
    });

    // focus in on open, back to the trigger on close
    useEffect(() => {
        const previouslyFocused = document.activeElement as HTMLElement | null;
        const dialog = dialogRef.current;

        const target =
            dialog?.querySelector<HTMLElement>('[data-autofocus]') ??
            dialog?.querySelector<HTMLElement>(`[data-modal-body] ${FOCUSABLE}`) ??
            dialog?.querySelector<HTMLElement>(FOCUSABLE) ??
            dialog;
        target?.focus();

        return () => {
            if (previouslyFocused && document.contains(previouslyFocused)) {
                previouslyFocused.focus();
            }
        };
    }, []);

    // lock page scroll while any modal is open
    useEffect(() => {
        if (scrollLocks === 0) {
            previousOverflow = document.body.style.overflow;
            document.body.style.overflow = 'hidden';
        }
        scrollLocks += 1;

        return () => {
            scrollLocks -= 1;
            if (scrollLocks === 0) {
                document.body.style.overflow = previousOverflow;
            }
        };
    }, []);

    // Escape closes and Tab is trapped, in the top-most modal only
    useEffect(() => {
        if (!isTop) return;

        const onKeyDown = (e: KeyboardEvent) => {
            if (e.key === 'Escape') {
                e.preventDefault();
                dismissRef.current();
                return;
            }

            if (e.key !== 'Tab') return;

            const dialog = dialogRef.current;
            if (!dialog) return;

            const items = Array.from(dialog.querySelectorAll<HTMLElement>(FOCUSABLE))
                .filter(el => el.offsetParent !== null);

            if (items.length === 0) {
                e.preventDefault();
                dialog.focus();
                return;
            }

            const first = items[0];
            const last = items[items.length - 1];
            const active = document.activeElement;

            if (e.shiftKey && (active === first || active === dialog)) {
                e.preventDefault();
                last.focus();
            } else if (!e.shiftKey && active === last) {
                e.preventDefault();
                first.focus();
            } else if (!dialog.contains(active)) {
                e.preventDefault();
                first.focus();
            }
        };

        document.addEventListener('keydown', onKeyDown);
        return () => document.removeEventListener('keydown', onKeyDown);
    }, [isTop]);

    return (<div
        className={styles.overlay}
        style={{zIndex: `calc(var(--z-modal) + ${index})`}}
        onMouseDown={(e) => {
            pressedOnOverlay.current = e.target === e.currentTarget;
        }}
        onClick={(e) => {
            if (e.target === e.currentTarget && pressedOnOverlay.current && isTop) {
                handleDismiss();
            }
        }}
    >
        <div
            ref={dialogRef}
            role="dialog"
            aria-modal="true"
            aria-labelledby={headerText ? titleId : undefined}
            aria-label={headerText ? undefined : ariaLabel}
            tabIndex={-1}
            className={clsx(styles.modal, className)}
        >
            <div className={clsx(styles.header, {[styles.noTitle]: !headerText})}>
                {headerText && <div id={titleId} className={styles.title}>{headerText}</div>}

                <button
                    type="button"
                    onClick={handleClose}
                    className={styles.closeBtn}
                    aria-label="Закрити"
                >
                    <X aria-hidden="true"/>
                </button>
            </div>

            <div className={styles.body} data-modal-body>
                {children}
            </div>

            {footer && <div className={styles.footer}>{footer}</div>}
        </div>
    </div>)
}
