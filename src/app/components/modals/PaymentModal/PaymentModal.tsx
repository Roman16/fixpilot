import {useId, useState} from "react";
import dayjs from "dayjs";
import toast from "react-hot-toast";
import {Modal} from "@/app/components/ui/Modal/Modal";
import {Button, Input} from "@/app/components/ui";
import {Price} from "@/app/components/ui/Price/Price";
import {ToggleChip} from "@/app/components/filters";
import {StatusPill} from "@/app/components/ui";
import {paymentMap} from "@/app/(protected)/orders/components/PaymentCell";
import {useOrdersMutations} from "@/hooks/orders/useOrdersMutations";
import {useModalStore} from "@/store/modalStore";
import {IOrder, PaymentMethod} from "@/types/order";
import styles from "./paymentModal.module.scss";

const METHODS: { value: PaymentMethod, label: string }[] = [
    {value: 'cash', label: 'Готівка'},
    {value: 'card', label: 'Картка'},
    {value: 'transfer', label: 'Переказ'},
];
const methodLabel = (m: PaymentMethod) => METHODS.find(x => x.value === m)?.label ?? m;

interface PaymentModalProps {
    /** the order the modal was opened for; kept in sync with API answers locally */
    modalProps?: IOrder;
}

export const PaymentModal = ({modalProps}: PaymentModalProps) => {
    const closeModal = useModalStore(state => state.closeModal);
    const openConfirm = useModalStore(state => state.openConfirm);
    const {addPayment, deletePayment} = useOrdersMutations();

    const formId = useId();
    const [order, setOrder] = useState<IOrder>(modalProps as IOrder);
    const [amount, setAmount] = useState('');
    const [method, setMethod] = useState<PaymentMethod>('cash');

    const total = order.total ?? 0;
    const paid = order.paid ?? 0;
    const debt = Math.max(0, Math.round((total - paid) * 100) / 100);
    const status = paymentMap[order.paymentStatus ?? 'unpaid'];
    const value = Number(amount.replace(',', '.'));
    const invalid = amount !== '' && (!Number.isFinite(value) || value <= 0 || value > debt);

    const handleAdd = async () => {
        if (!amount || invalid) return;
        const res = await addPayment.mutateAsync({id: order.id, amount: value, method});
        setOrder({...order, ...res.data});
        toast.success('Оплату внесено');
        closeModal();
    };

    const handleDelete = async (paymentId: string) => {
        const ok = await openConfirm('Видалити цю оплату? Борг за замовленням збільшиться.', {variant: 'danger', confirmText: 'Видалити'});
        if (!ok) return;
        const res = await deletePayment.mutateAsync({id: order.id, paymentId});
        setOrder({...order, ...res.data});
    };

    return (
        <Modal
            className={styles.modal}
            headerText={`Оплата замовлення №${String(order.orderNumber).padStart(3, '0')}`}
            footer={<div className={styles.footer}>
                <Button type="button" onClick={() => closeModal()}>Закрити</Button>
                {debt > 0 && (
                    <Button type="submit" form={formId} variant="primary" iconType="plus"
                            isLoading={addPayment.isPending} disabled={!amount || invalid}>
                        Внести оплату
                    </Button>
                )}
            </div>}
        >
            <div className={styles.content}>
            <div className={styles.summary}>
                <div><span>Сума</span><b><Price value={total}/></b></div>
                <div><span>Оплачено</span><b><Price value={paid}/></b></div>
                <div><span>Борг</span><b className={debt > 0 ? styles.debt : undefined}><Price value={debt}/></b></div>
                <StatusPill variant={status.variant}>{status.text}</StatusPill>
            </div>

            {debt > 0 && (
                <form id={formId} className={styles.form} onSubmit={e => { e.preventDefault(); handleAdd(); }}>
                    <Input
                        label="Сума оплати, ₴"
                        type="text"
                        inputMode="decimal"
                        value={amount}
                        onChange={e => setAmount(e.target.value)}
                        error={invalid ? `Від 0,01 до ${debt} ₴` : undefined}
                        placeholder={String(debt)}
                        className={styles.amount}
                        suffix={<button type="button" className={styles.fill} onClick={() => setAmount(String(debt))}>
                            Весь борг
                        </button>}
                    />
                    <div className={styles.methods} role="group" aria-label="Спосіб оплати">
                        {METHODS.map(m => (
                            <ToggleChip key={m.value} pressed={method === m.value} onClick={() => setMethod(m.value)}>
                                {m.label}
                            </ToggleChip>
                        ))}
                    </div>
                </form>
            )}

            <h3 className={styles.listTitle}>Історія оплат</h3>
            {order.payments?.length ? (
                <ul className={styles.list}>
                    {order.payments.map(p => (
                        <li key={p.id}>
                            <span>{dayjs(p.createdAt).format('DD.MM.YYYY HH:mm')}</span>
                            <span>{methodLabel(p.method)}</span>
                            <b><Price value={p.amount}/></b>
                            <Button iconType="delete" aria-label={`Видалити оплату ${p.amount} ₴`}
                                    isLoading={deletePayment.isPending && deletePayment.variables?.paymentId === p.id}
                                    onClick={() => handleDelete(p.id)}/>
                        </li>
                    ))}
                </ul>
            ) : <p className={styles.muted}>Оплат ще немає.</p>}
          </div>
        </Modal>
    );
};
