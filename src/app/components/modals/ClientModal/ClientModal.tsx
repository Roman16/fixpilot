import {Modal} from "@/app/components/ui/Modal/Modal";
import styles from "./сlientModal.module.scss";
import {ClientForm} from "@/app/components/forms/ClientForm/ClientForm";
import {useModalStore} from "@/store/modalStore";
import {IClient} from "@/types/client";
import {useClientsMutations} from "@/hooks/clients/useClientsMutations";
import {FC, useState} from "react";
import {FormError} from "@/app/components/ui";

interface ClientModalProps {
    modalProps?: IClient;
}

export const ClientModal: FC<ClientModalProps> = ({modalProps: client}) => {
    const {closeModal} = useModalStore()
    const {createClient, updateClient} = useClientsMutations();
    const [error, setError] = useState<string | null>(null);

    const submitHandler = async (data: IClient) => {
        setError(null);

        try {
            if (client?.id) {
                await updateClient.mutateAsync({...data, id: client.id});
            } else {
                await createClient.mutateAsync(data);
            }

            closeModal()
        } catch (e) {
            // the axios interceptor already toasted: keep the modal open and show the message inline
            setError(e instanceof Error ? e.message : 'Не вдалося зберегти');
        }
    };

    return (<Modal headerText={client?.id ? client.name : 'Новий клієнт'} className={styles.modal}>
        <ClientForm
            onSubmit={submitHandler}
            onClose={() => closeModal()}
            client={client}
            errorSlot={<FormError>{error}</FormError>}
            loading={createClient.isPending || updateClient.isPending}
        />
    </Modal>)
}