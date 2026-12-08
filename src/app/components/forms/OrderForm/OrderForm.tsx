import styles from "./orderForm.module.scss";
import {useForm, useFieldArray, Resolver} from "react-hook-form";
import {zodResolver} from "@hookform/resolvers/zod";
import {IOrder} from "@/types/order";
import React, {FC, useEffect, useId, useRef, useState} from "react";
import {ClientAutocomplete} from "@/app/components/ClientAutocomplete/ClientAutocomplete";
import {Button, Input} from "@/app/components/ui";
import {IVehicle} from "@/types/vehicles";
import {Select} from "@/app/components/ui/Select/Select";
import {pdf} from "@react-pdf/renderer";
import {PdfTemplate} from "@/utils/pdf/PdfTemplate";
import dayjs from "dayjs";
import {Works} from "@/app/components/forms/OrderForm/components/Works";
import {Materials} from "@/app/components/forms/OrderForm/components/Materials";
import {useProfile} from "@/hooks/profile/useProfile";
import {useModalStore} from "@/store/modalStore";
import {Price} from "@/app/components/ui/Price/Price";
import {OrderFormValues, orderFormSchema, toNumberOrNull} from "./orderFormSchema";

interface OrderFormProps {
  onSubmit: (data: any) => void;
  onClose: () => void;
  order?: IOrder | null;
  loading: boolean;
  /** server error (a `FormError`) rendered above the footer actions; the modal stays open */
  errorSlot?: React.ReactNode;
  /** reports whether the form differs from its initial values (used to confirm before dismissing) */
  onDirtyChange?: (dirty: boolean) => void;
}

type FormValues = OrderFormValues;

export const OrderForm: FC<OrderFormProps> = ({order, onSubmit, onClose, loading, errorSlot, onDirtyChange}) => {
  const openModal = useModalStore((state) => state.openModal);
  const {data: profile} = useProfile();
  const [vehicles, setVehicles] = useState<IVehicle[]>([]);
  const formRef = useRef<HTMLFormElement>(null);
  const clientSectionId = useId();

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    control,
    getValues,
    formState: {errors, isSubmitted}
  } = useForm<FormValues>({
    resolver: zodResolver(orderFormSchema) as Resolver<FormValues>,
    shouldFocusError: false, // custom fields (client, vehicle) are not registered inputs: focus is handled below
    defaultValues: {
      clientId: order?.clientId ?? null,
      client: order?.client ?? null,
      vehicleId: order?.vehicleId ?? null,
      vehicle: order?.vehicle ?? null,
      mileage: order?.mileage ?? null,
      works: order?.works ?? [{}],
      materials: order?.materials ?? [{}],
    },
  });

  // client / vehicle are set programmatically: re-validate them once the user has tried to submit
  const setField = (name: "clientId" | "client" | "vehicleId" | "vehicle" | "mileage", value: any) =>
    setValue(name, value, {shouldValidate: isSubmitted});

  const focusFirstError = () => {
    requestAnimationFrame(() => {
      formRef.current?.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus();
    });
  };

  // dirty = current values differ from the values at mount (setValue calls do not mark RHF dirty)
  const initialSnapshot = useRef<string | null>(null);
  const lastDirty = useRef(false);
  useEffect(() => {
    if (!onDirtyChange) return;
    if (initialSnapshot.current === null) initialSnapshot.current = JSON.stringify(getValues());

    const subscription = watch((values) => {
      const dirty = JSON.stringify(values) !== initialSnapshot.current;
      if (dirty !== lastDirty.current) {
        lastDirty.current = dirty;
        onDirtyChange(dirty);
      }
    });
    return () => subscription.unsubscribe();
  }, [watch, getValues, onDirtyChange]);

  const {
    fields: materialFields,
    append: appendMaterial,
    remove: removeMaterial
  } = useFieldArray({control, name: "materials"});


  const selectedClientId = watch("clientId");
  const selectedVehicleId = watch("vehicleId");

  const watchedWorks = watch("works");
  const watchedMaterials = watch("materials");

  const vehicleOptions = vehicles.map((v: IVehicle) => ({
    ...v,
    label: `${v.brand} ${v.model} ${v?.plate && `(${v.plate})`}`,
    value: v.id
  }));

  const generatePdfBlob = async () => {
    const formValues = watch();

    const blob = await pdf(
      <PdfTemplate
        order={{
          ...formValues,
          createdAt: order?.createdAt || dayjs().toString(),
          orderNumber: order?.orderNumber || 666
        } as React.ComponentProps<typeof PdfTemplate>['order']}
        profile={profile}
      />
    ).toBlob();

    return {blob, formValues};
  };

  const downloadPdfHandler = async () => {
    const {blob, formValues} = await generatePdfBlob();

    const fileName = `Наряд-замовлення_${formValues.vehicle?.brand || ""}_${formValues.vehicle?.plate || ""}.pdf`;
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = fileName;
    link.click();
    URL.revokeObjectURL(url);
  };

  const shareViaTelegramHandler = async () => {
    const {blob, formValues} = await generatePdfBlob();

    const fileName = `Наряд-замовлення_${formValues.vehicle?.brand || ""}_${formValues.vehicle?.plate || ""}.pdf`;
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = fileName;
    link.click();
    URL.revokeObjectURL(url);

    const clientName = formValues.client?.name || '';
    const vehicle = `${formValues.vehicle?.brand || ''} ${formValues.vehicle?.model || ''}`.trim();
    const total = watchedMaterials.reduce((s, i) => s + Number(i.price || 0), 0)
      + watchedWorks.reduce((s, i) => s + Number(i.price || 0), 0);

    const message =
      `Вітаємо, ${clientName}!\n` +
      `Наряд-замовлення №${order?.orderNumber} на ${vehicle}.\n` +
      `Сума до сплати: ${total} ₴`;

    await navigator.clipboard.writeText(message);

    const phone = formValues.client?.phone?.replace(/\D/g, '');
    window.open(`https://t.me/+${phone}`, '_blank');
  };

  const total = watchedMaterials.reduce((sum, item) => sum + Number(item.price || 0), 0)
    + watchedWorks.reduce((sum, item) => sum + Number(item.price || 0), 0);

  const canComplete = order?.status !== 'completed' && order?.status !== 'archived' && !!order?.id;

  return (
    <form
      ref={formRef}
      className={styles.form}
      noValidate
      onSubmit={handleSubmit((values) => onSubmit(values), focusFirstError)}
    >
      <div className={styles.body}>
        <section className={styles.section} aria-labelledby={clientSectionId}>
          <h3 id={clientSectionId} className={styles.sectionTitle}>Клієнт і транспорт</h3>

          <div className={styles.generalInfo}>
            <div className={styles.clientRow}>
              <ClientAutocomplete
                disabled={!!order?.id}
                value={selectedClientId}
                error={errors.clientId?.message}
                onChange={(client) => {
                  const vehicle = client?.vehicles?.[0] || null;
                  setField("clientId", client?.id || '')
                  setField("client", client || null)
                  setField("vehicleId", vehicle?.id ?? null)
                  setField("mileage", vehicle?.mileage ?? null)
                  setVehicles(client?.vehicles || [])
                }}
                onSetVehicles={(arr = []) => setVehicles(arr)}
              />

              <Button
                type={'button'}
                iconType={'addUser'}
                aria-label="Додати клієнта"
                onClick={() => openModal('clientModal')}
              />
            </div>

            <div className={styles.clientRow}>
              <Select<IVehicle>
                label="Транспортний засіб"
                options={vehicleOptions}
                disabled={!selectedClientId || !!order?.id}
                error={errors.vehicleId?.message}
                value={order?.id ? `${order.vehicle?.brand} ${order.vehicle?.model} ${order.vehicle?.plate && `(${order.vehicle.plate})`}` : selectedVehicleId}
                onChange={(id, vehicle) => {
                  setField("vehicleId", id)
                  setField("mileage", vehicle.mileage)
                  setField("vehicle", vehicle)
                }}
              />
              <Button
                disabled={!selectedClientId || !!order?.id}
                type={'button'}
                iconType={'addVehicle'}
                aria-label="Додати транспортний засіб"
                onClick={() => openModal('vehiclesModal', {id: selectedClientId})}
              />
            </div>

            <Input
              className={styles.mileage}
              label="Пробіг"
              type="number"
              inputMode="numeric"
              {...register("mileage", {setValueAs: toNumberOrNull})}
              error={errors.mileage?.message}
              suffix={'км'}
              disabled={!selectedVehicleId}
            />
          </div>
        </section>

        <Works
          control={control}
          register={register}
          watched={watchedWorks}
          errors={errors.works}
          setValue={setValue}
          appendMaterial={appendMaterial}
        />

        <Materials
          control={control}
          register={register}
          watched={watchedMaterials}
          errors={errors.materials}
          fields={materialFields}
          append={appendMaterial}
          remove={removeMaterial}
          setValue={setValue}
        />

        <div className={styles.extraActions}>
          <Button
            type="button"
            iconType={'print'}
            onClick={downloadPdfHandler}
          >
            Завантажити PDF
          </Button>

          <Button
            type="button"
            onClick={shareViaTelegramHandler}
            disabled={loading}
          >
            Надіслати клієнту
          </Button>
        </div>
      </div>

      <div className={styles.footer}>
        {errorSlot}

        <div className={styles.actions}>
          <div className={styles.total}>
            <span>Разом до сплати</span>
            <strong><Price value={total}/></strong>
          </div>

          <div className={styles.buttons}>
            <Button
              type="button"
              onClick={onClose}
              disabled={loading}
            >
              Скасувати
            </Button>

            {canComplete && <Button
              type={'button'}
              isLoading={loading}
              onClick={handleSubmit((values) => onSubmit({...values, status: 'completed'}), focusFirstError)}
            >
              Виконано
            </Button>}

            <Button
              type="submit"
              variant="primary"
              isLoading={loading}
            >
              Зберегти
            </Button>
          </div>
        </div>
      </div>
    </form>
  );
};
