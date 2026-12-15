import {
	IExecuteFunctions,
	INodeExecutionData,
	INodeType,
	INodeTypeDescription,
} from 'n8n-workflow';

export class SyncProducts implements INodeType {
	description: INodeTypeDescription = {
		displayName: 'Sync Products',
		name: 'syncProducts',
		icon: 'file:chatbot.svg',
		group: ['transform'],
		version: 1,
		description: 'Trigger product synchronization from external sources',
		defaults: {
			name: 'Sync Products',
		},
		inputs: ['main'],
		outputs: ['main'],
		credentials: [
			{
				name: 'chatbotApi',
				required: true,
			},
		],
		properties: [
			{
				displayName: 'Sync Type',
				name: 'syncType',
				type: 'options',
				options: [
					{
						name: 'Full Sync',
						value: 'full',
						description: 'Sync all products from source',
					},
					{
						name: 'Incremental',
						value: 'incremental',
						description: 'Sync only updated products',
					},
				],
				default: 'incremental',
				description: 'Type of product synchronization',
			},
			{
				displayName: 'Generate Embeddings',
				name: 'generateEmbeddings',
				type: 'boolean',
				default: true,
				description: 'Whether to generate embeddings for products after sync',
			},
			{
				displayName: 'Wait for Completion',
				name: 'waitForCompletion',
				type: 'boolean',
				default: false,
				description: 'Whether to wait for sync to complete before continuing',
			},
		],
	};

	async execute(this: IExecuteFunctions): Promise<INodeExecutionData[][]> {
		const items = this.getInputData();
		const returnData: INodeExecutionData[] = [];
		const credentials = await this.getCredentials('chatbotApi');

		for (let i = 0; i < items.length; i++) {
			const syncType = this.getNodeParameter('syncType', i) as string;
			const generateEmbeddings = this.getNodeParameter('generateEmbeddings', i) as boolean;
			const waitForCompletion = this.getNodeParameter('waitForCompletion', i) as boolean;

			const options = {
				method: 'POST',
				uri: `${credentials.apiUrl}/api/v1/products/sync`,
				body: {
					sync_type: syncType,
					generate_embeddings: generateEmbeddings,
				},
				json: true,
				headers: {
					Authorization: `Bearer ${credentials.apiToken}`,
				},
			};

			const response = await this.helpers.request(options);

			// If waiting for completion, poll the status
			if (waitForCompletion && response.job_id) {
				const jobId = response.job_id;
				let completed = false;
				let attempts = 0;
				const maxAttempts = 60; // 5 minutes max

				while (!completed && attempts < maxAttempts) {
					await new Promise(resolve => setTimeout(resolve, 5000)); // Wait 5 seconds

					const statusOptions = {
						method: 'GET',
						uri: `${credentials.apiUrl}/api/v1/products/sync/${jobId}/status`,
						json: true,
						headers: {
							Authorization: `Bearer ${credentials.apiToken}`,
						},
					};

					const statusResponse = await this.helpers.request(statusOptions);

					if (statusResponse.status === 'completed' || statusResponse.status === 'failed') {
						completed = true;
						returnData.push({
							json: statusResponse,
							pairedItem: { item: i },
						});
					}

					attempts++;
				}

				if (!completed) {
					returnData.push({
						json: {
							...response,
							timeout: true,
							message: 'Sync is still running after timeout',
						},
						pairedItem: { item: i },
					});
				}
			} else {
				returnData.push({
					json: response,
					pairedItem: { item: i },
				});
			}
		}

		return [returnData];
	}
}
