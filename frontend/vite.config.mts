import tailwind from '@tailwindcss/vite'
export default {plugins:[tailwind()],server:{strictPort:true,proxy:{'/api':'http://127.0.0.1:'+(process.env.IQ_PORT||8000)}}}
