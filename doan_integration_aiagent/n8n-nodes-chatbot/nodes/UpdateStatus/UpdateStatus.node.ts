import {
	IExecuteFunctions,
	INodeExecutionData,
	INodeType,
	INodeTypeDescription,
} from 'n8n-workflow';

export class UpdateStatus implements INodeType {
	description: INodeTypeDescription = {
		displayName: 'Update Conversation Status',
		name: 'updateStatus',
		icon: 'file:chatbot.svg',
		group: ['transform'],
		version: 1,
		description: 'Update the status of a chatbot conversation',
		defaults: {
			name: 'Update Status',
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
				displayName: 'Conversation ID',
				name: 'conversationId',
				type: 'string',
				default: '',
				required: true,
				description: 'The ID of the conversation',
			},
			{
				displayName: 'Status',
				name: 'status',
				type: 'options',
				options: [
					{
						name: 'AI Handling',
						value: 'ai_handling',
						description: 'AI is responding to the conversation',
					},
					{
						name: 'Staff Handling',
						value: 'staff_handling',
						description: 'Staff member is responding',
					},
					{
						name: 'Resolved',
						value: 'resolved',
						description: 'Conversation is closed',
					},
				],
				default: 'resolved',
				required: true,
				description: 'The new status for the conversation',
			},
			{
				displayName: 'Assign to Staff ID',
				name: 'assignedStaffId',
				type: 'string',
				displayOptions: {
					show: {
						status: ['staff_handling'],
					},
				},
				default: '',
				description: 'Staff member ID to assign the conversation to',
			},
		],
	};

	async execute(this: IExecuteFunctions): Promise<INodeExecutionData[][]> {
		const items = this.getInputData();
		const returnData: INodeExecutionData[] = [];
		const credentials = await this.getCredentials('chatbotApi');

		for (let i = 0; i < items.length; i++) {
			const conversationId = this.getNodeParameter('conversationId', i) as string;
			const status = this.getNodeParameter('status', i) as string;
			const assignedStaffId = this.getNodeParameter('assignedStaffId', i, '') as string;

			const body: any = {
				status: status,
			};

			if (assignedStaffId) {
				body.assigned_staff_id = assignedStaffId;
			}

			const options = {
				method: 'PATCH',
				uri: `${credentials.apiUrl}/api/v1/conversations/${conversationId}/status`,
				body,
				json: true,
				headers: {
					Authorization: `Bearer ${credentials.apiToken}`,
				},
			};

			const response = await this.helpers.request(options);

			returnData.push({
				json: response,
				pairedItem: { item: i },
			});
		}

		return [returnData];
	}
}
