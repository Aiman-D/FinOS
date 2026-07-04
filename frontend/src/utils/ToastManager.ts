export type ToastMessage = {
  id: string;
  title: string;
  message: string;
  type?: 'alert' | 'info' | 'success';
};

export let toastCallback: (msg: ToastMessage) => void = () => {};

export const setToastCallback = (cb: (msg: ToastMessage) => void) => {
  toastCallback = cb;
};

export const pushToast = (msg: Omit<ToastMessage, 'id'>) => {
  toastCallback({ ...msg, id: Math.random().toString(36).substr(2, 9) });
};
